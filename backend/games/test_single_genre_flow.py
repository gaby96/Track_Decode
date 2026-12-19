from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from gameplay.models import GameTurn
from lobby.models import Player, Team
from music.models import Genre

from .models import Game


class SingleGenreFlowTests(TestCase):
    def setUp(self):
        self.host = get_user_model().objects.create_user(
            username="single-genre-host",
            password="test-pass-123",
        )
        self.client.force_login(self.host)

    def create_ready_game(self, *, rounds_per_team=1):
        game = Game.objects.create(
            host=self.host,
            name="Single Genre Game",
            number_of_teams=2,
            rounds_per_team=rounds_per_team,
            status=Game.Status.VOTING_CLOSED,
            registration_open=False,
        )

        for position in (1, 2):
            team = Team.objects.create(
                game=game,
                name=f"Team {position}",
                color="#6366F1",
                position=position,
            )
            leader = Player.objects.create(
                game=game,
                team=team,
                display_name=f"Leader {position}",
            )
            team.leader = leader
            team.save(update_fields=["leader"])

        return game

    def create_genre(self, game, name="Afrobeats"):
        genre = Genre.objects.create(
            owner=self.host,
            name=name,
            color="#F59E0B",
            spotify_playlist_id="37i9dQZF1DWYkaDif7Ztbp",
        )
        game.genres.add(genre)
        return genre

    def test_start_game_assigns_its_only_genre_automatically(self):
        game = self.create_ready_game()
        genre = self.create_genre(game)

        response = self.client.post(
            reverse("games:start-game", kwargs={"game_id": game.pk})
        )

        self.assertEqual(response.status_code, 200)
        active_turn = GameTurn.objects.get(
            pk=response.json()["active_turn"]["id"]
        )
        self.assertEqual(active_turn.status, GameTurn.Status.GENRE_SELECTED)
        self.assertEqual(active_turn.genre, genre)

    def test_start_game_keeps_genre_spin_when_multiple_genres_exist(self):
        game = self.create_ready_game()
        self.create_genre(game, "Afrobeats")
        self.create_genre(game, "Disco")

        response = self.client.post(
            reverse("games:start-game", kwargs={"game_id": game.pk})
        )

        self.assertEqual(response.status_code, 200)
        active_turn = GameTurn.objects.get(
            pk=response.json()["active_turn"]["id"]
        )
        self.assertEqual(active_turn.status, GameTurn.Status.ACTIVE)
        self.assertIsNone(active_turn.genre)

    def test_start_game_does_not_use_unmapped_catalog_genre(self):
        game = self.create_ready_game()
        Genre.objects.create(
            owner=self.host,
            name="Legacy Billboard",
            color="#2563EB",
            spotify_playlist_id="37i9dQZF1DXcBWIGoYBM5M",
        )

        response = self.client.post(
            reverse("games:start-game", kwargs={"game_id": game.pk})
        )

        self.assertEqual(response.status_code, 200)
        active_turn = GameTurn.objects.get(
            pk=response.json()["active_turn"]["id"]
        )
        self.assertEqual(active_turn.status, GameTurn.Status.ACTIVE)
        self.assertIsNone(active_turn.genre)

    def test_game_state_repairs_existing_active_single_genre_turn(self):
        game = self.create_ready_game()
        genre = self.create_genre(game)
        game.status = Game.Status.IN_PROGRESS
        game.current_round = 1
        game.save(update_fields=["status", "current_round"])
        team = game.teams.order_by("position").first()
        self.assertIsNotNone(team)
        turn = GameTurn.objects.create(
            game=game,
            team=team,
            round_number=1,
            turn_position=1,
            status=GameTurn.Status.ACTIVE,
        )

        response = self.client.get(
            reverse(
                "games:game-state",
                kwargs={"join_token": game.join_token},
            )
        )

        self.assertEqual(response.status_code, 200)
        turn.refresh_from_db()
        self.assertEqual(turn.status, GameTurn.Status.GENRE_SELECTED)
        self.assertEqual(turn.genre, genre)
        self.assertEqual(
            response.json()["current_turn"]["genre"]["id"],
            str(genre.pk),
        )

    def test_advancing_assigns_only_genre_to_next_team(self):
        game = self.create_ready_game()
        genre = self.create_genre(game)
        start_response = self.client.post(
            reverse("games:start-game", kwargs={"game_id": game.pk})
        )
        current_turn = GameTurn.objects.get(
            pk=start_response.json()["active_turn"]["id"]
        )
        current_turn.status = GameTurn.Status.COMPLETED
        current_turn.save(update_fields=["status"])

        response = self.client.post(
            reverse(
                "games:advance-turn",
                kwargs={
                    "game_id": game.pk,
                    "turn_id": current_turn.pk,
                },
            )
        )

        self.assertEqual(response.status_code, 200)
        next_turn = GameTurn.objects.get(
            pk=response.json()["active_turn"]["id"]
        )
        self.assertEqual(next_turn.status, GameTurn.Status.GENRE_SELECTED)
        self.assertEqual(next_turn.genre, genre)

    def test_new_round_assigns_only_genre_to_first_team(self):
        game = self.create_ready_game(rounds_per_team=2)
        genre = self.create_genre(game)
        self.client.post(reverse("games:start-game", kwargs={"game_id": game.pk}))
        GameTurn.objects.filter(game=game, round_number=1).update(
            status=GameTurn.Status.COMPLETED
        )

        response = self.client.post(
            reverse("games:start-next-round", kwargs={"game_id": game.pk})
        )

        self.assertEqual(response.status_code, 201)
        active_turn = GameTurn.objects.get(
            pk=response.json()["active_turn"]["id"]
        )
        self.assertEqual(active_turn.status, GameTurn.Status.GENRE_SELECTED)
        self.assertEqual(active_turn.genre, genre)
