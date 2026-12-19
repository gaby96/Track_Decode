import json

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from games.models import Game

from .models import Genre


class GameGenreCreationTests(TestCase):
    def setUp(self):
        self.host = get_user_model().objects.create_user(
            username="genre-host",
            password="test-pass-123",
        )
        self.client.force_login(self.host)

    def test_game_and_genres_are_created_together(self):
        response = self.client.post(
            reverse("games:game-list-create"),
            data=json.dumps(
                {
                    "name": "Genre Night",
                    "number_of_teams": 3,
                    "rounds_per_team": 2,
                    "new_genres": [
                        {
                            "name": "Afrobeats",
                            "color": "#F59E0B",
                            "spotify_playlist_id": (
                                "https://open.spotify.com/playlist/"
                                "37i9dQZF1DWYkaDif7Ztbp?si=test"
                            ),
                            "exclude_explicit": True,
                        },
                        {
                            "name": "Disco",
                            "color": "#EC4899",
                            "spotify_playlist_id": "37i9dQZF1DX1MUPbVKMgJE",
                            "exclude_explicit": False,
                        },
                    ],
                }
            ),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 201)
        game = Game.objects.get(name="Genre Night")
        self.assertEqual(game.host, self.host)
        self.assertEqual(game.genres.count(), 2)

        afrobeats = game.genres.get(name="Afrobeats")
        self.assertEqual(
            afrobeats.spotify_playlist_id,
            "37i9dQZF1DWYkaDif7Ztbp",
        )
        self.assertTrue(afrobeats.is_enabled)
        self.assertTrue(afrobeats.exclude_explicit)
        self.assertEqual(afrobeats.owner, self.host)

    def test_invalid_genre_prevents_game_creation(self):
        response = self.client.post(
            reverse("games:game-list-create"),
            data=json.dumps(
                {
                    "name": "Broken Genre Night",
                    "number_of_teams": 2,
                    "rounds_per_team": 1,
                    "new_genres": [
                        {
                            "name": "Rock",
                            "color": "not-a-color",
                            "spotify_playlist_id": "not a playlist",
                            "exclude_explicit": True,
                        }
                    ],
                }
            ),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(Game.objects.filter(name="Broken Genre Night").exists())
        self.assertFalse(Genre.objects.filter(name="Rock").exists())

    def test_game_requires_at_least_one_genre(self):
        response = self.client.post(
            reverse("games:game-list-create"),
            data=json.dumps(
                {
                    "name": "No Genres",
                    "number_of_teams": 2,
                    "rounds_per_team": 1,
                    "genre_ids": [],
                    "new_genres": [],
                }
            ),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(Game.objects.filter(name="No Genres").exists())

    def test_existing_catalog_genre_can_be_reused_across_games(self):
        genre = Genre.objects.create(
            owner=self.host,
            name="Disco",
            spotify_playlist_id="37i9dQZF1DX1MUPbVKMgJE",
        )

        for game_name in ("Disco One", "Disco Two"):
            response = self.client.post(
                reverse("games:game-list-create"),
                data=json.dumps(
                    {
                        "name": game_name,
                        "number_of_teams": 2,
                        "rounds_per_team": 1,
                        "genre_ids": [str(genre.pk)],
                    }
                ),
                content_type="application/json",
            )
            self.assertEqual(response.status_code, 201)

        self.assertEqual(genre.games.count(), 2)
        self.assertEqual(Genre.objects.filter(owner=self.host).count(), 1)

    def test_host_cannot_use_another_hosts_genre(self):
        other_host = get_user_model().objects.create_user(
            username="other-genre-host",
            password="test-pass-123",
        )
        genre = Genre.objects.create(
            owner=other_host,
            name="Private Rock",
            spotify_playlist_id="37i9dQZF1DWXRqgorJj26U",
        )

        response = self.client.post(
            reverse("games:game-list-create"),
            data=json.dumps(
                {
                    "name": "Wrong Catalog",
                    "number_of_teams": 2,
                    "rounds_per_team": 1,
                    "genre_ids": [str(genre.pk)],
                }
            ),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(Game.objects.filter(name="Wrong Catalog").exists())

    def test_genre_catalog_only_lists_signed_in_hosts_genres(self):
        own_genre = Genre.objects.create(
            owner=self.host,
            name="Afrobeats",
            spotify_playlist_id="37i9dQZF1DWYkaDif7Ztbp",
        )
        other_host = get_user_model().objects.create_user(
            username="catalog-neighbor",
            password="test-pass-123",
        )
        Genre.objects.create(
            owner=other_host,
            name="Jazz",
            spotify_playlist_id="37i9dQZF1DXbITWG1ZJKYt",
        )

        response = self.client.get(reverse("games:genre-catalog"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual([entry["id"] for entry in response.json()], [str(own_genre.pk)])
