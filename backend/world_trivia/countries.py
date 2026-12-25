import json
import re
from functools import lru_cache

import httpx
from django.conf import settings
from redis import Redis

CACHE_KEY = "track_decode:world_trivia:countries:en:v1"


def flag_url(code: str) -> str:
    return f"{settings.FLAGCDN_BASE_URL}/w320/{code}.png"


@lru_cache(maxsize=1)
def _redis():
    return Redis.from_url(
        settings.REDIS_CHANNEL_URL, socket_connect_timeout=3, socket_timeout=3
    )


def _download():
    response = httpx.get(f"{settings.FLAGCDN_BASE_URL}/en/codes.json", timeout=5)
    response.raise_for_status()
    data = response.json()
    if not isinstance(data, dict):
        raise ValueError("Invalid FlagCDN response")

    countries = {}
    for code, name in data.items():
        if not re.fullmatch("[a-z]{2}", code) or code in {"eu", "un"}:
            continue
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Invalid country name")
        countries[code] = name.strip()
    if len(countries) < 190:
        raise ValueError("Incomplete country list")
    return countries


def get_countries():
    cache = _redis()
    cached = cache.get(CACHE_KEY)
    if cached:
        return json.loads(cached)

    # Concurrent workers share one initial fetch. Only cache validated data.
    with cache.lock(f"{CACHE_KEY}:lock", timeout=30, blocking_timeout=12):
        cached = cache.get(CACHE_KEY)
        if cached:
            return json.loads(cached)
        countries = _download()
        cache.set(CACHE_KEY, json.dumps(countries))
        return countries
