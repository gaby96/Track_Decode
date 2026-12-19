from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from gameplay.models import GameTurn, ScoreEvent
from lobby.models import LeaderVote, Player, Team
from music.models import Genre, Track

from .models import Game


class GameDeleteTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.host = user_model.objects.create_user(
            username="delete-host",
            password="test-pass-123",
        )
        self.other_host = user_model.objects.create_user(
            username="other-host",
            password="test-pass-123",
        )
        self.client.force_login(self.host)

    def create_game(self, *, status=Game.Status.LOBBY_OPEN, host=None):
        return Game.objects.create(
            host=host or self.host,
            name=f"Delete Test {status}",
            number_of_teams=2,
            status=status,
            registration_open=status == Game.Status.LOBBY_OPEN,
            finished_at=(
                timezone.now()
                if status == Game.Status.FINISHED
                else None
            ),
        )

    def delete_url(self, game):
        return reverse("games:delete-game", kwargs={"game_id": game.pk})

    def test_host_can_delete_finished_game_and_related_records(self):
        game = self.create_game(status=Game.Status.FINISHED)
        genre = Genre.objects.create(
            owner=self.host,
            name="Rock",
            color="#EF4444",
            spotify_playlist_id="37i9dQZF1DWXRqgorJj26U",
        )
        game.genres.add(genre)
        track = Track.objects.create(
            spotify_track_id="shared-delete-track",
            spotify_uri="spotify:track:shared-delete-track",
            title="Shared Track",
            artist="Shared Artist",
            duration_ms=180000,
        )
        team = Team.objects.create(
            game=game,
            name="Team 1",
            color="#EF4444",
            position=1,
        )
        voter = Player.objects.create(
            game=game,
            team=team,
            display_name="Voter",
        )
        candidate = Player.objects.create(
            game=game,
            team=team,
            display_name="Candidate",
        )
        team.leader = candidate
        team.save(update_fields=["leader"])
        LeaderVote.objects.create(
            team=team,
            voter=voter,
            candidate=candidate,
        )
        turn = GameTurn.objects.create(
            game=game,
            team=team,
            genre=genre,
            track=track,
            round_number=1,
            turn_position=1,
            status=GameTurn.Status.COMPLETED,
        )
        ScoreEvent.objects.create(
            game=game,
            turn=turn,
            team=team,
            song_title_correct=True,
            artist_correct=True,
            points=3,
            awarded_by=self.host,
        )

        response = self.client.delete(self.delete_url(game))

        self.assertEqual(response.status_code, 204)
        self.assertFalse(Game.objects.filter(pk=game.pk).exists())
        self.assertTrue(Genre.objects.filter(pk=genre.pk).exists())
        self.assertFalse(Team.objects.filter(pk=team.pk).exists())
        self.assertFalse(Player.objects.filter(game_id=game.pk).exists())
        self.assertFalse(GameTurn.objects.filter(pk=turn.pk).exists())
        self.assertFalse(ScoreEvent.objects.filter(game_id=game.pk).exists())
        self.assertFalse(LeaderVote.objects.filter(team_id=team.pk).exists())
        self.assertTrue(Track.objects.filter(pk=track.pk).exists())

    def test_host_can_delete_games_that_have_not_started(self):
        statuses = (
            Game.Status.LOBBY_OPEN,
            Game.Status.LOBBY_CLOSED,
            Game.Status.TEAMS_ASSIGNED,
            Game.Status.VOTING_OPEN,
            Game.Status.VOTING_CLOSED,
            Game.Status.READY,
        )

        for game_status in statuses:
            with self.subTest(game_status=game_status):
                game = self.create_game(status=game_status)
                response = self.client.delete(self.delete_url(game))

                self.assertEqual(response.status_code, 204)
                self.assertFalse(Game.objects.filter(pk=game.pk).exists())

    def test_live_and_paused_games_cannot_be_deleted(self):
        for game_status in (Game.Status.IN_PROGRESS, Game.Status.PAUSED):
            with self.subTest(game_status=game_status):
                game = self.create_game(status=game_status)
                response = self.client.delete(self.delete_url(game))

                self.assertEqual(response.status_code, 409)
                self.assertTrue(Game.objects.filter(pk=game.pk).exists())

    def test_host_cannot_delete_another_hosts_game(self):
        game = self.create_game(
            status=Game.Status.FINISHED,
            host=self.other_host,
        )

        response = self.client.delete(self.delete_url(game))

        self.assertEqual(response.status_code, 404)
        self.assertTrue(Game.objects.filter(pk=game.pk).exists())

    def test_delete_requires_authentication(self):
        game = self.create_game(status=Game.Status.FINISHED)
        self.client.logout()

        response = self.client.delete(self.delete_url(game))

        self.assertEqual(response.status_code, 403)
        self.assertTrue(Game.objects.filter(pk=game.pk).exists())

    def test_delete_requires_csrf_token(self):
        game = self.create_game(status=Game.Status.FINISHED)
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.host)

        rejected_response = csrf_client.delete(self.delete_url(game))
        self.assertEqual(rejected_response.status_code, 403)

        csrf_response = csrf_client.get(reverse("games:csrf-token"))
        csrf_token = csrf_response.json()["csrfToken"]
        accepted_response = csrf_client.delete(
            self.delete_url(game),
            headers={"X-CSRFToken": csrf_token},
        )

        self.assertEqual(accepted_response.status_code, 204)
        self.assertFalse(Game.objects.filter(pk=game.pk).exists())
