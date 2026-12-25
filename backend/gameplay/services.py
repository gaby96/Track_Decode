from django.db.models import Sum
from django.utils import timezone
from games.models import Game
from lobby.models import Team
from rest_framework import status
from rest_framework.response import Response

from .models import GameTurn, ScoreEvent


class GameTurnService:
    @staticmethod
    def complete_turn_and_get_team_total(
        turn: GameTurn,
        game: Game,
        team: Team
    ):
        completed_at = timezone.now()
        
        GameTurn.objects.filter(
            pk=turn.pk,
        ).update(
            status=GameTurn.Status.COMPLETED,
            completed_at=completed_at,
        )

        team_total_result = ScoreEvent.objects.filter(
            game=game,
            team=team,
        ).aggregate(
            total=Sum("points"),
        )

        return completed_at, team_total_result


    @staticmethod
    def check_game_and_turn_status(game: Game, turn: GameTurn):
        if game.status != Game.Status.IN_PROGRESS:
            return Response(
                {"detail": ("The game is not currently in progress.")},
                status=status.HTTP_409_CONFLICT,
            )

        if turn.status != GameTurn.Status.ANSWER_REVEALED:
            return Response(
                {
                    "detail": (
                        "The answer must be revealed before points can be awarded."
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )