import time
from typing import Any, cast

import httpx
from django.conf import settings
from django.contrib.sessions.backends.base import SessionBase

from .models import SpotifyCredential


class SpotifyNotConnectedError(Exception):
    pass


class SpotifyServiceError(Exception):
    pass


def store_spotify_tokens(user: object, tokens: dict[str, Any]) -> SpotifyCredential:
    access_token = str(tokens.get("access_token") or "")
    refresh_token = str(tokens.get("refresh_token") or "")
    expires_at = int(cast(int, tokens.get("expires_at", 0)))

    credential, _ = SpotifyCredential.objects.update_or_create(
        host_id=getattr(user, "pk", user),
        defaults={
            "access_token": access_token,
            "refresh_token": refresh_token,
            "expires_at": expires_at,
        },
    )
    return credential


def get_spotify_tokens_for_user(user: object) -> dict[str, Any] | None:
    try:
        credential = SpotifyCredential.objects.get(
            host_id=getattr(user, "pk", user),
        )
    except SpotifyCredential.DoesNotExist:
        return None

    if not credential.access_token:
        return None

    return {
        "access_token": credential.access_token,
        "refresh_token": credential.refresh_token,
        "expires_at": credential.expires_at,
    }


def get_valid_access_token(
    session: SessionBase | None,
    *,
    user_id: object | None = None,
) -> str:
    tokens = (
        get_spotify_tokens_for_user(user_id)
        if user_id is not None
        else None
    )

    if tokens is None and session is not None:
        tokens = cast(
            dict[str, Any] | None,
            session.get("spotify_tokens"),
        )
        if tokens and user_id is not None:
            store_spotify_tokens(user_id, tokens)
            session.pop("spotify_tokens", None)
            session.modified = True

    if not tokens:
        raise SpotifyNotConnectedError

    access_token = tokens.get("access_token")
    expires_at = int(cast(int, tokens.get("expires_at", 0)))

    if access_token and expires_at > int(time.time()) + 60:
        return cast(str, access_token)

    refresh_token = tokens.get("refresh_token")

    if not refresh_token:
        if session is not None:
            session.pop("spotify_tokens", None)
        raise SpotifyNotConnectedError

    client_id = cast(
        str,
        getattr(settings, "SPOTIFY_CLIENT_ID"),
    )
    client_secret = cast(
        str,
        getattr(settings, "SPOTIFY_CLIENT_SECRET"),
    )

    try:
        response = httpx.post(
            "https://accounts.spotify.com/api/token",
            data={
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
            },
            auth=(client_id, client_secret),
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
            },
            timeout=15.0,
        )
        response.raise_for_status()
    except httpx.HTTPError as error:
        raise SpotifyServiceError from error

    refreshed_data = response.json()
    refreshed_access_token = refreshed_data.get("access_token")

    if not refreshed_access_token:
        raise SpotifyServiceError

    refreshed_tokens = {
        "access_token": refreshed_access_token,
        "refresh_token": refreshed_data.get(
            "refresh_token",
            refresh_token,
        ),
        "expires_at": (
            int(time.time())
            + int(refreshed_data.get("expires_in", 3600))
        ),
    }

    if user_id is not None:
        store_spotify_tokens(user_id, refreshed_tokens)
    elif session is not None:
        session["spotify_tokens"] = refreshed_tokens
        session.modified = True

    return cast(str, refreshed_access_token)

