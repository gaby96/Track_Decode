from datetime import timedelta
from unittest.mock import patch

from asgiref.sync import async_to_sync
from channels.routing import URLRouter
from channels.testing import WebsocketCommunicator
from django.contrib.auth import get_user_model
from django.test import override_settings
from game_types.models import GameType
from games.models import Game
from games.routing import websocket_urlpatterns
from lobby.models import Player, Team
from lobby.player_sessions import PLAYER_SESSIONS_KEY
from rest_framework.test import APITestCase

from .models import Answer, Question
from .services import REVEAL_TIME, score
from .tasks import advance_question


@override_settings(
    CHANNEL_LAYERS={"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}}
)
class WorldGameTests(APITestCase):
    def setUp(self):
        host = get_user_model().objects.create_user(username="host")
        self.client.force_authenticate(host)
        self.game = Game.objects.create(
            host=host,
            number_of_teams=2,
            rounds_per_team=2,
            game_type_id=GameType.WORLD,
            status=Game.Status.TEAMS_ASSIGNED,
            registration_open=False,
        )
        self.players = []
        for i in range(2):
            team = Team.objects.create(
                game=self.game, name=f"Team {i}", position=i + 1, color="#0088ff"
            )
            for j in range(2):
                self.players.append(
                    Player.objects.create(
                        team=team, game=self.game, display_name=f"P{i}{j}"
                    )
                )
        self.token = self.game.join_token
        self.base = f"/api/games/{self.game.pk}/"
        self.state_url = f"/api/games/{self.token}/state/"
        self.url = f"/api/world-trivia/{self.token}/answers/"
        catalog = patch(
            "world_trivia.services.get_countries",
            return_value={
                "gh": "Ghana",
                "cz": "Czechia",
                "ca": "Canada",
                "de": "Germany",
                "fr": "France",
            },
        )
        catalog.start()
        self.addCleanup(catalog.stop)
        self.assertEqual(self.client.post(self.base + "start/").status_code, 200)
        self.q = Question.objects.get()
        self.data = {"question_id": str(self.q.pk), "choice": self.q.correct_index}

    def bind(self, i):
        session = self.client.session
        session[PLAYER_SESSIONS_KEY] = {str(self.token): str(self.players[i].pk)}
        session.save()

    def at(self, ms):
        return patch(
            "django.utils.timezone.now",
            return_value=self.q.opens_at + timedelta(milliseconds=ms),
        )

    def test_auto_advance_schedules_next_flag_and_finishes_once(self):
        args = (str(self.game.pk), str(self.q.pk))
        with self.at(14999), patch.object(advance_question, "retry", side_effect=RuntimeError) as retry:
            with self.assertRaises(RuntimeError):
                advance_question(*args)
            retry.assert_called_once_with(eta=self.q.closes_at + REVEAL_TIME)
        with self.at(15000), patch.object(advance_question, "apply_async") as schedule:
            with self.captureOnCommitCallbacks(execute=True):
                advance_question(*args)
            second = Question.objects.get(number=2)
            schedule.assert_called_once_with(
                args=[str(self.game.pk), str(second.pk)], eta=second.closes_at + REVEAL_TIME
            )
        self.q = second
        with self.at(15000):
            advance_question(*args)
            self.game.refresh_from_db()
            self.assertEqual(self.game.status, Game.Status.IN_PROGRESS)
            advance_question(str(self.game.pk), str(second.pk))
            self.game.refresh_from_db()
            self.assertEqual(self.game.status, Game.Status.FINISHED)
            self.assertEqual(self.game.questions.count(), 2)

    def test_pending_timer_is_harmless_after_restart(self):
        self.client.post(self.base + "restart/")
        with self.at(16000):
            advance_question(str(self.game.pk), str(self.q.pk))
        self.game.refresh_from_db()
        self.assertEqual(self.game.status, Game.Status.LOBBY_OPEN)
        self.assertFalse(self.game.questions.exists())

    def test_scoring(self):
        self.assertEqual(
            [score(ms) for ms in (0, 499, 500, 1200, 2400, 3000, 9999)],
            [1000, 1000, 975, 940, 880, 850, 500],
        )

    def test_answer_window_and_access(self):
        self.bind(0)
        self.assertEqual(
            self.client.post(self.url, self.data, format="json").status_code, 409
        )
        self.assertEqual(self.client.post(self.base + "rounds/next/").status_code, 409)
        self.assertEqual(self.client.post(self.base + "finish/").status_code, 409)
        with self.at(10000):
            self.assertEqual(
                self.client.post(self.url, self.data, format="json").status_code, 409
            )
        with self.at(1000):
            self.assertEqual(
                self.client.post(
                    self.url, {**self.data, "choice": 4}, format="json"
                ).status_code,
                409,
            )
            self.client.cookies.clear()
            self.assertEqual(
                self.client.post(self.url, self.data, format="json").status_code, 409
            )
        self.assertFalse(Answer.objects.exists())

    def test_fastest_fingers_only_after_reveal(self):
        for index, ms in enumerate([2000, 400, 300, 1500]):
            self.bind(index)
            with self.at(ms):
                self.client.post(self.url, self.data, format="json")
                self.assertNotIn("fastest_fingers", self.client.get(self.state_url).data["world"])
        with self.at(10000):
            world = self.client.get(self.state_url).data["world"]
            self.assertNotIn("elapsed_ms", world)
            self.assertEqual(world["fastest_fingers"], [
                {"name": "P10", "points": 1000},
                {"name": "P01", "points": 1000},
                {"name": "P11", "points": 925},
            ])

    def test_round_trip(self):
        self.bind(0)
        wrong = {**self.data, "choice": (self.q.correct_index + 1) % 4}
        with self.at(1200):
            self.client.post(self.url, self.data, format="json")
            self.assertEqual(
                self.client.post(self.url, wrong, format="json").data["choice"],
                self.q.correct_index,
            )
            state = self.client.get(self.state_url).data
            self.assertNotIn("correct_index", state["world"])
            self.assertEqual(state["standings"][0]["total_points"], 0)
        with self.at(2400):
            self.bind(1)
            self.client.post(self.url, self.data, format="json")
            self.bind(2)
            self.client.post(self.url, wrong, format="json")
        self.assertEqual(Answer.objects.count(), 3)
        with self.at(11000):
            state = self.client.get(self.state_url).data
            self.assertEqual(state["world"]["fastest_fingers"], [
                {"name": "P00", "points": 940},
                {"name": "P01", "points": 880},
            ])
            self.assertEqual(state["world"]["points"], 0)
            self.assertEqual(state["standings"][0]["total_points"], 1820)
            self.assertEqual(
                self.client.get(f"/api/games/join/{self.token}/leaderboard/").data[
                    "leaderboard"
                ][0]["score"],
                1820,
            )
            self.assertEqual(
                self.client.post(self.base + "rounds/next/").status_code, 200
            )
        self.q = Question.objects.get(number=2)
        self.assertNotEqual(self.q.country, Question.objects.get(number=1).country)
        with self.at(200):
            self.assertEqual(
                self.client.post(self.url, self.data, format="json").status_code, 409
            )
            self.bind(0)
            self.client.post(
                self.url,
                {"question_id": str(self.q.pk), "choice": self.q.correct_index},
                format="json",
            )
        with self.at(12000):
            self.assertEqual(
                self.client.post(self.base + "rounds/next/").status_code, 409
            )
            self.assertEqual(
                self.client.post(self.base + "finish/").data["winners"][0]["score"],
                2820,
            )
            players = self.client.get(self.state_url).data["world"]["players"]
            self.assertEqual(players[0]["points"], 1940)
            self.assertEqual(players[-1]["points"], 0)
            self.assertEqual(self.client.post(self.base + "restart/").status_code, 200)
            self.assertFalse(Question.objects.exists())
            self.assertFalse(Answer.objects.exists())

    def test_socket_receipt(self):
        self.bind(0)
        session = self.client.session

        async def send():
            ws = WebsocketCommunicator(
                URLRouter(websocket_urlpatterns), f"/ws/games/{self.token}/"
            )
            ws.scope["session"] = session
            self.assertTrue((await ws.connect())[0])
            await ws.receive_json_from()
            await ws.send_json_to({"type": "world.answer", **self.data})
            reply = await ws.receive_json_from()
            self.assertEqual(reply, {"type": "world.receipt", **self.data})
            await ws.disconnect()

        with self.at(1000):
            async_to_sync(send)()
        self.assertEqual(Answer.objects.get().points, 950)
