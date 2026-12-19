from games.models import Game

from .models import Genre


def get_enabled_genres_for_game(game: Game) -> list[Genre]:
    return list(game.genres.filter(is_enabled=True).order_by("name"))


def get_single_enabled_game_genre(game: Game) -> Genre | None:
    genres = get_enabled_genres_for_game(game)

    return genres[0] if len(genres) == 1 else None
