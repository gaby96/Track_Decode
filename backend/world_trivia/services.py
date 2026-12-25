import secrets
from datetime import timedelta
from functools import partial
from uuid import UUID

import httpx
from django.db import IntegrityError, transaction
from django.db.models import Count, Min, Q, Sum
from django.utils import timezone
from game_types.models import GameType
from games.models import Game
from games.realtime import broadcast_game_event
from lobby.player_sessions import get_session_player
from redis.exceptions import RedisError
from rest_framework.response import Response

from .countries import flag_url, get_countries
from .models import Answer, Question

DURATION_MS = 10_000
REVEAL_TIME = timedelta(seconds=5)


def score(elapsed_ms):
    if elapsed_ms < 500:
        return 1000
    # Round to nearest point, including half points rounded up.
    return 1000 - (elapsed_ms * 500 + DURATION_MS // 2 - 1) // DURATION_MS


def open_question(game, *, first=False):
    # The caller locks the room for the entire transition.
    if first:
        if game.status not in (Game.Status.TEAMS_ASSIGNED, Game.Status.VOTING_CLOSED):
            return Response({"detail": "Assign teams before starting."}, status=409)
        if (
            game.teams.count() != game.number_of_teams
            or game.teams.filter(players=None).exists()
        ):
            return Response({"detail": "Each team needs a player."}, status=409)
    elif (
        game.status != Game.Status.IN_PROGRESS
        or game.questions.filter(closes_at__gt=timezone.now()).exists()
    ):
        return Response(
            {"detail": "Wait for the current flag to be revealed."}, status=409
        )
    if game.current_round >= game.rounds_per_team:
        return Response({"detail": "All questions have been played."}, status=409)

    try:
        catalog = get_countries()
    except (httpx.HTTPError, RedisError, ValueError):
        return Response({"detail": "Flags unavailable. Please retry."}, status=503)
    remaining = set(catalog).difference(
        game.questions.values_list("country", flat=True)
    )
    if not remaining or game.rounds_per_team > len(catalog):
        return Response(
            {"detail": f"Choose at most {len(catalog)} questions."}, status=400
        )

    country = secrets.choice(tuple(remaining))
    rng = secrets.SystemRandom()
    choices = rng.sample(sorted(set(catalog.values()) - {catalog[country]}), 3)
    correct = rng.randrange(4)
    choices.insert(correct, catalog[country])
    opens = timezone.now() + timedelta(seconds=3)
    game.current_round += 1
    game.status = Game.Status.IN_PROGRESS
    game.registration_open = False
    game.save(
        update_fields=["current_round", "status", "registration_open", "updated_at"]
    )
    question = Question.objects.create(
        game=game,
        number=game.current_round,
        country=country,
        options=choices,
        correct_index=correct,
        opens_at=opens,
        closes_at=opens + timedelta(milliseconds=DURATION_MS),
    )
    data = {
        "started": True,
        "round_number": game.current_round,
        "question_id": str(question.pk),
    }
    transaction.on_commit(
        partial(broadcast_game_event, game.join_token, "world.question", data),
        robust=True,
    )
    from .tasks import advance_question

    transaction.on_commit(
        partial(advance_question.apply_async, args=[str(game.pk), str(question.pk)],
                eta=question.closes_at + REVEAL_TIME),
        robust=True,
    )
    return Response(data)


def submit(session, token, question_id, choice, *, received=None):
    # Socket arrival time precedes the database worker queue.
    received = received or timezone.now()
    if type(choice) is not int or not 0 <= choice < 4:
        return {"error": "Choose one of the four answers."}
    try:
        question_id = UUID(str(question_id))
    except ValueError:
        return {"error": "Invalid question."}
    player = get_session_player(session, join_token=token)
    if not player or not player.team_id:
        return {"error": "Join a team to answer."}
    question = Question.objects.filter(
        pk=question_id,
        game_id=player.game_id,
        game__status=Game.Status.IN_PROGRESS,
        game__game_type_id=GameType.WORLD,
        opens_at__lte=received,
        closes_at__gt=received,
    ).first()
    if not question:
        return {"error": "This question is not open."}
    elapsed = int((received - question.opens_at).total_seconds() * 1000)
    try:
        answer, _ = Answer.objects.get_or_create(
            question=question,
            player=player,
            defaults={
                "team_id": player.team_id,
                "choice": choice,
                "elapsed_ms": elapsed,
                "points": score(elapsed) if choice == question.correct_index else 0,
            },
        )
    except IntegrityError:
        return {"error": "The room has changed. Refresh to continue."}
    # Replays acknowledge the original selection without leaking correctness.
    return {"choice": answer.choice}


def team_points(game, now):
    if game.game_type_id == GameType.WORLD:
        return Sum(
            "flag_answers__points",
            filter=Q(
                flag_answers__question__game=game,
                flag_answers__question__closes_at__lte=now,
            ),
            default=0,
        )
    return Sum("score_events__points", filter=Q(score_events__game=game), default=0)


def world_state(game, session, now):
    question = game.questions.filter(number=game.current_round).first()
    if not question:
        return None
    player = get_session_player(session, join_token=game.join_token)
    answers = question.answers
    mine = answers.filter(player=player).first() if player else None
    revealed = now >= question.closes_at
    data = {
        "id": str(question.pk),
        "number": question.number,
        "flag_url": flag_url(question.country),
        "options": question.options,
        "server_time": now,
        "opens_at": question.opens_at,
        "closes_at": question.closes_at,
        "advance_at": question.closes_at + REVEAL_TIME,
        "answered": answers.count(),
        "choice": mine.choice if mine else None,
        "can_play": bool(player and player.team_id),
        "revealed": revealed,
    }
    if revealed:
        fastest = (
            answers.filter(points__gt=0)
            .select_related("player")
            .order_by("elapsed_ms", "pk")[:3]
        )
        data.update(
            correct_index=question.correct_index,
            points=mine.points if mine else 0,
            fastest_fingers=[
                {"name": answer.player.display_name, "points": answer.points}
                for answer in fastest
            ],
        )
    if game.status == Game.Status.FINISHED:
        players = (
            game.players.select_related("team")
            .annotate(
                total=Sum("flag_answers__points", default=0),
                correct=Count("flag_answers", filter=Q(flag_answers__points__gt=0)),
                best=Min(
                    "flag_answers__elapsed_ms", filter=Q(flag_answers__points__gt=0)
                ),
            )
            .order_by("-total", "display_name")
        )
        data["players"] = [
            {
                "id": str(p.pk),
                "name": p.display_name,
                "team": p.team.name if p.team else "",
                "points": p.total,
                "correct": p.correct,
                "best_ms": p.best,
            }
            for p in players
        ]
    return data
