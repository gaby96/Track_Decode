from functools import partial
from typing import cast

from django.db import transaction
from lobby.models import Team
from world_trivia.services import team_points

from .models import Game
from .realtime import broadcast_game_event


def finish_game(game, finished_at):
    """Finalize a locked room and publish the same standings for any finish path."""
    game.status = Game.Status.FINISHED
    game.registration_open = False
    game.finished_at = finished_at
    game.save(
        update_fields=[
            "status",
            "registration_open",
            "finished_at",
            "updated_at",
        ]
    )

    teams = Team.objects.filter(game=game).annotate(
        total_points=team_points(game, finished_at)
    ).order_by("position")
    standings: list[dict[str, object]] = []
    for team in teams:
        total_score = getattr(team, "total_points", 0)

        standings.append(
            {
                # Strings are safe for both DRF JSON responses
                # and the Channels Redis serializer.
                "team_id": str(team.pk),
                "team_name": team.name,
                "color": team.color,
                "score": total_score,
                "team_position": team.position,
            }
        )

    standings.sort(
        key=lambda entry: (
            -cast(int, entry["score"]),
            cast(int, entry["team_position"]),
        )
    )

    previous_score: int | None = None
    current_rank = 0

    for index, entry in enumerate(
        standings,
        start=1,
    ):
        entry_score = cast(
            int,
            entry["score"],
        )

        if entry_score != previous_score:
            current_rank = index

        entry["rank"] = current_rank
        previous_score = entry_score

    winning_score = cast(int, standings[0]["score"]) if standings else 0

    winners: list[dict[str, object]] = [
        {
            "team_id": entry["team_id"],
            "team_name": entry["team_name"],
            "color": entry["color"],
            "score": entry["score"],
            "rank": entry["rank"],
        }
        for entry in standings
        if cast(int, entry["score"]) == winning_score
    ]

    event_data = {
        "game_id": str(game.pk),
        "status": game.status,
        "registration_open": game.registration_open,
        "finished_at": finished_at.isoformat(),
        "winners": winners,
        "standings": standings,
    }

    transaction.on_commit(
        partial(
            broadcast_game_event,
            game.join_token,
            "game.finished",
            event_data,
        ),
        robust=True,
    )

    return winners, standings
