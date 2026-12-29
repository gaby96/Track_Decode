from datetime import timedelta
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.sessions.backends.db import SessionStore
from django.contrib.sessions.models import Session
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.utils import timezone
from game_types.models import GameType
from games.models import Game
from world_trivia.models import Answer, Question

from lobby.models import LeaderVote, Player, Team
from lobby.player_sessions import PLAYER_SESSIONS_KEY


class CleanupTests(TestCase):
    def setUp(self):
        self.host = get_user_model().objects.create_user(username="host")
        self.admin = get_user_model().objects.create_user(username="admin", is_staff=True, is_superuser=True)
        self.game = Game.objects.create(
            name="Flags", host=self.host, game_type_id=GameType.WORLD,
            status=Game.Status.FINISHED, number_of_teams=2,
        )
        self.team = Team.objects.create(game=self.game, name="Team", position=1)
        self.old, self.live, self.missing = [
            Player.objects.create(game=self.game, team=self.team, display_name=name)
            for name in ("old", "live", "missing")
        ]
        self.team.leader = self.old
        self.team.save()
        self.expired = self.session(self.old, -60)
        self.valid = self.session(self.live, 3600)
        question = Question.objects.create(
            game=self.game, number=1, country="gh", options=["Ghana"],
            correct_index=0, opens_at=timezone.now(), closes_at=timezone.now(),
        )
        for player in [self.old, self.live]:
            Answer.objects.create(
                question=question, player=player, team=self.team,
                choice=0, elapsed_ms=120, points=1000,
            )
        LeaderVote.objects.create(team=self.team, voter=self.live, candidate=self.old)
        LeaderVote.objects.create(team=self.team, voter=self.old, candidate=self.missing)

    def session(self, player, seconds):
        session = SessionStore()
        session[PLAYER_SESSIONS_KEY] = {str(self.game.join_token): str(player.pk)}
        session.set_expiry(timezone.now() + timedelta(seconds=seconds))
        session.create()
        return session.session_key

    def cleanup(self, *args):
        output = StringIO()
        call_command("cleanup_expired_players", *args, stdout=output)
        return output.getvalue()

    def test_preview_cleanup_and_repeat(self):
        counts = "players=2 answers=1 votes=2 sessions=1"
        self.assertIn("would delete " + counts, self.cleanup("--dry-run"))
        self.assertEqual(Player.objects.count(), 3)
        self.assertEqual(Session.objects.count(), 2)
        self.assertIn("deleted " + counts, self.cleanup())
        self.assertEqual(Player.objects.get(), self.live)
        self.assertEqual(Answer.objects.get().player, self.live)
        self.assertFalse(LeaderVote.objects.exists())
        self.assertEqual(Session.objects.get().pk, self.valid)
        self.team.refresh_from_db()
        self.assertIsNone(self.team.leader)
        self.assertEqual(Game.objects.get().host, self.host)
        self.assertTrue(get_user_model().objects.filter(pk=self.admin.pk).exists())
        self.assertIn("players=0 answers=0 votes=0 sessions=0", self.cleanup())

    def test_unfinished_games_keep_players(self):
        for status in Game.Status.values:
            if status != Game.Status.FINISHED:
                Game.objects.filter(pk=self.game.pk).update(status=status)
                self.cleanup()
                self.assertEqual(Player.objects.count(), 3, status)
        self.assertEqual(Session.objects.get().pk, self.valid)

    def test_any_live_session_protects_player(self):
        self.session(self.old, 3600)
        self.cleanup()
        self.assertTrue(Player.objects.filter(pk=self.old.pk).exists())

    def test_unreadable_live_session_stops_cleanup(self):
        for value in ["broken", SessionStore().encode({PLAYER_SESSIONS_KEY: []})]:
            Session.objects.filter(pk=self.valid).update(session_data=value)
            with self.assertRaises(CommandError):
                self.cleanup()
            self.assertEqual(Player.objects.count(), 3)
            self.assertEqual(Session.objects.count(), 2)

    def test_session_delete_failure_rolls_back_cascades(self):
        from django.db.models.query import QuerySet
        original = QuerySet.delete

        def fail_sessions(query):
            if query.model is Session:
                raise RuntimeError("session cleanup failed")
            return original(query)

        with patch.object(QuerySet, "delete", fail_sessions):
            with self.assertRaises(RuntimeError):
                self.cleanup()
        self.assertEqual(Player.objects.count(), 3)
        self.assertEqual(Answer.objects.count(), 2)
        self.assertEqual(LeaderVote.objects.count(), 2)
