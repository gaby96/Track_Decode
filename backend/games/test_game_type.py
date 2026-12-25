from django.contrib.auth import get_user_model
from django.db.models import ProtectedError
from game_types.models import GameType
from rest_framework.test import APITestCase

from games.models import Game


class GameTypeTests(APITestCase):
    def setUp(self):
        self.host = get_user_model().objects.create_user(username="quiz-host")
        self.client.force_authenticate(self.host)
        self.details = {"name": "Quiz night", "number_of_teams": 2}

    def test_world_room_persists_without_playlists(self):
        response = self.client.post(
            "/api/games/", {**self.details, "game_type": "WORLD_TRIVIA"}, format="json"
        )
        self.assertEqual(response.status_code, 201, response.data)
        game = Game.objects.get(pk=response.data["id"])
        self.assertEqual(game.game_type_id, GameType.WORLD)
        self.assertEqual(game.game_type.name, "World Trivia")
        with self.assertRaises(ProtectedError):
            game.game_type.delete()
        self.assertFalse(game.genres.exists())
        self.assertEqual(self.client.get("/api/games/").data[0]["game_type"], "WORLD_TRIVIA")

    def test_default_stays_music_and_requires_genres(self):
        game = Game.objects.create(host=self.host, **self.details)
        self.assertEqual(game.game_type_id, GameType.MUSIC)
        response = self.client.post("/api/games/", self.details, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("genres", response.data)

    def test_unknown_type_is_rejected(self):
        response = self.client.post(
            "/api/games/", {**self.details, "game_type": "OTHER"}, format="json"
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("game_type", response.data)
