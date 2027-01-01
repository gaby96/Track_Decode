import secrets
from functools import partial
from typing import TypedDict, cast
from uuid import UUID

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from games.models import Game
from games.realtime import broadcast_game_event
from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from lobby.models import Player, Team
from lobby.serializers import ChangeTeamSerializer


class AssignTeamsView(APIView):
    permission_classes = (IsAuthenticated,)

    def post(
        self,
        request: Request,
        game_id: UUID,
    ):
        with transaction.atomic():
            game = get_object_or_404(
                Game.objects.select_for_update(),
                pk=game_id,
                host=request.user,
            )

            if game.registration_open:
                return Response(
                    {
                        "detail": ("Close registration before assigning teams."),
                    },
                    status=status.HTTP_409_CONFLICT,
                )

            if game.status != Game.Status.LOBBY_CLOSED:
                return Response(
                    {
                        "detail": (
                            "Teams can only be assigned after the lobby "
                            "has been closed."
                        ),
                    },
                    status=status.HTTP_409_CONFLICT,
                )

            players = list(Player.objects.select_for_update().filter(game=game))

            if len(players) < game.number_of_teams:
                return Response(
                    {
                        "detail": ("There must be at least one player for each team."),
                        "player_count": len(players),
                        "number_of_teams": game.number_of_teams,
                    },
                    status=status.HTTP_409_CONFLICT,
                )

            # Securely randomize player order.
            secrets.SystemRandom().shuffle(players)

            team_colors = [
                "#EF4444",
                "#3B82F6",
                "#22C55E",
                "#F59E0B",
                "#8B5CF6",
                "#EC4899",
                "#06B6D4",
                "#F97316",
            ]

            created_teams: list[Team] = []

            for position in range(1, game.number_of_teams + 1):
                team = Team.objects.create(
                    game=game,
                    name=f"Team {position}",
                    color=team_colors[(position - 1) % len(team_colors)],
                    position=position,
                )
                created_teams.append(team)

            # Assign players in rotation. This guarantees that team sizes
            # differ by no more than one player.
            for index, player in enumerate(players):
                assigned_team = created_teams[index % len(created_teams)]

                Player.objects.filter(pk=player.pk).update(team=assigned_team)
                player.team = assigned_team

            # Solo-player teams do not need a separate election step.
            for team in created_teams:
                members = [player for player in players if player.team_id == team.pk]

                if len(members) != 1:
                    continue

                leader = members[0]
                Team.objects.filter(pk=team.pk).update(leader=leader)
                team.leader = leader
                team.leader_id = leader.pk

            game.status = Game.Status.TEAMS_ASSIGNED
            game.save(
                update_fields=[
                    "status",
                    "updated_at",
                ]
            )

            teams_payload: list[dict[str, object]] = []

            teams = Team.objects.filter(game=game).order_by("position")

            for team in teams:
                team_players = Player.objects.filter(team=team).order_by("display_name")

                teams_payload.append(
                    {
                        "id": str(team.pk),
                        "name": team.name,
                        "color": team.color,
                        "position": team.position,
                        "players": [
                            {
                                "id": str(player.pk),
                                "display_name": player.display_name,
                            }
                            for player in team_players
                        ],
                    }
                )

            response_data = {
                "game_id": str(game.pk),
                "status": game.status,
                "teams": teams_payload,
            }

            transaction.on_commit(
                partial(
                    broadcast_game_event,
                    game.join_token,
                    "teams.assigned",
                    response_data,
                )
            )

        return Response(
            response_data,
            status=status.HTTP_200_OK,
        )




class TeamConflict(APIException):
    status_code = status.HTTP_409_CONFLICT


class TeamChangeData(TypedDict):
    source_team_id: UUID
    team_id: UUID
    swap_player_id: UUID | None

class ChangeTeamView(APIView):
    permission_classes = (IsAuthenticated,)

    @transaction.atomic
    def patch(self, request: Request, game_id: UUID, player_id: UUID):
        serializer = ChangeTeamSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = cast(TeamChangeData, serializer.validated_data)
        source = data["source_team_id"]
        target = data["team_id"]
        swap_id = data.get("swap_player_id")

        # Write first to serialize edits even on SQLite, which ignores FOR UPDATE.
        owned = Game.objects.filter(pk=game_id, host=request.user)
        if not owned.filter(
            registration_open=False, status=Game.Status.TEAMS_ASSIGNED
        ).update(updated_at=timezone.now()):
            get_object_or_404(owned)
            raise TeamConflict("Teams can only change before voting or gameplay starts.")

        game = owned.get()
        teams = list(Team.objects.select_for_update().filter(
            game=game, pk__in=[source, target]
        ))
        if len(teams) != 2:
            raise TeamConflict("Choose a different team in this game.")

        players = Player.objects.filter(game=game)
        player = get_object_or_404(players.select_for_update(), pk=player_id)
        if player.team_id != source:
            raise TeamConflict("This player's team changed. Reopen the dialog.")
        if swap_id:
            partner = get_object_or_404(players.select_for_update(), pk=swap_id)
            if partner.team_id != target:
                raise TeamConflict("The swap player's team changed. Choose again.")
            players.filter(pk=swap_id).update(team_id=source)
        elif not players.filter(team_id=source).exclude(pk=player_id).exists():
            raise TeamConflict("A team cannot be empty. Swap players instead.")

        players.filter(pk=player_id).update(team_id=target)
        for team in teams:
            members = list(players.filter(team=team).values_list("pk", flat=True)[:2])
            Team.objects.filter(pk=team.pk).update(
                leader_id=members[0] if len(members) == 1 else None
            )

        transaction.on_commit(
            partial(broadcast_game_event, game.join_token, "teams.changed", {})
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class RemovePlayerView(APIView):
    permission_classes = (IsAuthenticated,)

    @transaction.atomic
    def delete(self, request: Request, game_id: UUID, player_id: UUID):
        owned = Game.objects.filter(pk=game_id, host=request.user)
        stages = (Game.Status.LOBBY_OPEN, Game.Status.LOBBY_CLOSED, Game.Status.TEAMS_ASSIGNED)
        if not owned.filter(status__in=stages).update(updated_at=timezone.now()):
            get_object_or_404(owned)
            raise TeamConflict("Players can only be removed before voting or gameplay starts.")

        game = owned.get()
        players = Player.objects.filter(game=game)
        player = get_object_or_404(players.select_for_update(), pk=player_id)
        team_id = player.team_id
        if request.query_params.get("source_team_id", "") != str(team_id or ""):
            raise TeamConflict("This player's team changed. Check the roster and try again.")
        if team_id:
            remaining = list(players.filter(team_id=team_id).exclude(
                pk=player_id
            ).values_list("pk", flat=True)[:2])
            if not remaining:
                raise TeamConflict("Move another player to this team before removing its last member.")
            Team.objects.filter(game=game, pk=team_id).update(
                leader_id=remaining[0] if len(remaining) == 1 else None
            )
        player.delete()
        transaction.on_commit(partial(
            broadcast_game_event, game.join_token, "player.removed",
            {"player_id": str(player_id), "player_count": players.count()},
        ))
        return Response(status=status.HTTP_204_NO_CONTENT)
