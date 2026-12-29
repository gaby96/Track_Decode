import time
from unittest.mock import Mock, patch

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase
from django.utils import timezone
from game_types.models import GameType
from gameplay.models import GameTurn
from games.models import Game
from lobby.models import Team

from .models import SpotifyCredential, SpotifyPlaybackJob
from .services import get_valid_access_token
from .tasks import stop_spotify_playback


class SpotifyCredentialSecurityTests(TestCase):
    def setUp(self) -> None:
        self.host = get_user_model().objects.create_user(
            username="spotify-host",
            password="test-pass-123",
        )
        game_type, _ = GameType.objects.get_or_create(
            code=GameType.MUSIC,
            defaults={"name": "Music Trivia"},
        )
        self.game = Game.objects.create(
            host=self.host,
            game_type=game_type,
            name="Credential Test",
            number_of_teams=2,
            status=Game.Status.IN_PROGRESS,
            current_round=1,
            registration_open=False,
        )
        self.team = Team.objects.create(
            game=self.game,
            name="Team 1",
            color="#EF4444",
            position=1,
        )

    def test_credentials_are_host_scoped_and_encrypted_at_rest(self) -> None:
        credential = SpotifyCredential.objects.create(
            host=self.host,
            access_token="secret-access-token",
            refresh_token="secret-refresh-token",
            expires_at=int(time.time()) + 3600,
        )

        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT access_token, refresh_token "
                "FROM spotify_spotifycredential "
                "WHERE id = %s",
                [credential.pk],
            )
            raw = cursor.fetchone()
        self.assertTrue(raw[0].startswith("fernet:"))
        self.assertTrue(raw[1].startswith("fernet:"))

        refreshed = SpotifyCredential.objects.get(pk=credential.pk)
        self.assertEqual(refreshed.access_token, "secret-access-token")
        self.assertEqual(refreshed.refresh_token, "secret-refresh-token")

    def test_refresh_persists_credentials_on_the_host(self) -> None:
        SpotifyCredential.objects.create(
            host=self.host,
            access_token="expired-access-token",
            refresh_token="host-refresh-token",
            expires_at=0,
        )
        response = Mock()
        response.raise_for_status.return_value = None
        response.json.return_value = {
            "access_token": "refreshed-access-token",
            "refresh_token": "new-host-refresh-token",
            "expires_in": 3600,
        }

        with patch("spotify.services.httpx.post", return_value=response):
            access_token = get_valid_access_token(
                None,
                user_id=self.host.pk,
            )

        self.assertEqual(access_token, "refreshed-access-token")
        credential = SpotifyCredential.objects.get(host=self.host)
        self.assertEqual(credential.access_token, "refreshed-access-token")
        self.assertEqual(credential.refresh_token, "new-host-refresh-token")

    def test_worker_accepts_only_matching_opaque_job(self) -> None:
        SpotifyCredential.objects.create(
            host=self.host,
            access_token="secret-access-token",
            refresh_token="",
            expires_at=int(time.time()) + 3600,
        )
        self.game.spotify_device_id = "device-123"
        self.game.save(update_fields=["spotify_device_id"])
        started_at = timezone.now()
        turn = GameTurn.objects.create(
            game=self.game,
            team=self.team,
            round_number=1,
            turn_position=1,
            status=GameTurn.Status.PLAYING,
            playback_started_at=started_at,
        )
        job = SpotifyPlaybackJob.objects.create(
            host=self.host,
            game=self.game,
            turn=turn,
            playback_started_at=started_at,
        )
        spotify_response = Mock()
        spotify_response.raise_for_status.return_value = None

        with (
            patch(
                "spotify.tasks.httpx.put",
                return_value=spotify_response,
            ) as mocked_put,
            patch("spotify.tasks.broadcast_game_event"),
        ):
            stop_spotify_playback(str(job.pk))

        turn.refresh_from_db()
        job.refresh_from_db()
        self.assertEqual(turn.status, GameTurn.Status.AWAITING_ANSWER)
        self.assertEqual(job.status, SpotifyPlaybackJob.Status.STOPPED)
        mocked_put.assert_called_once()

    def test_worker_rejects_stale_playback_job(self) -> None:
        SpotifyCredential.objects.create(
            host=self.host,
            access_token="secret-access-token",
            refresh_token="",
            expires_at=int(time.time()) + 3600,
        )
        self.game.spotify_device_id = "device-123"
        self.game.save(update_fields=["spotify_device_id"])
        started_at = timezone.now()
        turn = GameTurn.objects.create(
            game=self.game,
            team=self.team,
            round_number=1,
            turn_position=1,
            status=GameTurn.Status.PLAYING,
            playback_started_at=started_at,
        )
        job = SpotifyPlaybackJob.objects.create(
            host=self.host,
            game=self.game,
            turn=turn,
            playback_started_at=started_at,
        )
        turn.playback_started_at = timezone.now()
        turn.save(update_fields=["playback_started_at"])

        with patch("spotify.tasks.httpx.put") as mocked_put:
            stop_spotify_playback(str(job.pk))

        turn.refresh_from_db()
        job.refresh_from_db()
        self.assertEqual(turn.status, GameTurn.Status.PLAYING)
        self.assertEqual(job.status, SpotifyPlaybackJob.Status.PENDING)
        mocked_put.assert_not_called()
