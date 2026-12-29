import logging

import httpx
from celery import shared_task
from django.db import transaction
from django.utils import timezone
from gameplay.models import GameTurn
from games.realtime import broadcast_game_event

from .models import SpotifyPlaybackJob
from .services import (
    SpotifyNotConnectedError,
    SpotifyServiceError,
    get_valid_access_token,
)

logger = logging.getLogger(__name__)


@shared_task(ignore_result=True)
def stop_spotify_playback(
    playback_job_id: str,
) -> None:
    job = (
        SpotifyPlaybackJob.objects.select_related(
            "host",
            "game",
            "turn",
            "turn__game",
            "turn__team",
            "turn__genre",
        )
        .filter(pk=playback_job_id)
        .first()
    )

    if job is None or job.status != SpotifyPlaybackJob.Status.PENDING:
        return

    turn = job.turn
    if turn.game_id != job.game_id:
        return
    if turn.game.host_id != job.host_id:
        return
    if turn.status != GameTurn.Status.PLAYING:
        return
    if turn.playback_started_at != job.playback_started_at:
        return

    game = job.game
    device_id = game.spotify_device_id.strip()

    if not device_id:
        return

    try:
        access_token = get_valid_access_token(
            None,
            user_id=job.host_id,
        )

        spotify_response = httpx.put(
            "https://api.spotify.com/v1/me/player/pause",
            headers={
                "Authorization": f"Bearer {access_token}",
            },
            params={
                "device_id": device_id,
            },
            timeout=15.0,
        )
        spotify_response.raise_for_status()

    except (
        SpotifyNotConnectedError,
        SpotifyServiceError,
        httpx.HTTPError,
    ):
        logger.exception(
            "Spotify playback could not be stopped for turn %s.",
            turn.pk,
        )
        return

    playback_stopped_at = timezone.now()

    with transaction.atomic():
        updated_count = GameTurn.objects.filter(
            pk=turn.pk,
            game_id=job.game_id,
            status=GameTurn.Status.PLAYING,
            playback_started_at=job.playback_started_at,
        ).update(
            status=GameTurn.Status.AWAITING_ANSWER,
            playback_stopped_at=playback_stopped_at,
        )
        if updated_count:
            SpotifyPlaybackJob.objects.filter(
                pk=job.pk,
                status=SpotifyPlaybackJob.Status.PENDING,
            ).update(status=SpotifyPlaybackJob.Status.STOPPED)

    # Another request may have stopped the turn first.
    if updated_count == 0:
        return

    genre = turn.genre

    event_data = {
        "game_id": str(game.pk),
        "turn_id": str(turn.pk),
        "turn_status": GameTurn.Status.AWAITING_ANSWER,
        "reason": "clip_complete",
        "playback_stopped_at": (
            playback_stopped_at.isoformat()
        ),
        "team": {
            "id": str(turn.team.pk),
            "name": turn.team.name,
            "color": turn.team.color,
        },
        "genre": (
            {
                "id": str(genre.pk),
                "name": genre.name,
                "color": genre.color,
            }
            if genre is not None
            else None
        ),
    }

    try:
        broadcast_game_event(
            game.join_token,
            "playback.stopped",
            event_data,
        )
    except Exception:
        # The playback has already stopped successfully. A temporary
        # Redis/WebSocket failure should not mark this Celery task as
        # failed or change the completed database update.
        logger.exception(
            "Could not broadcast playback.stopped for turn %s.",
            turn_id,
        )
