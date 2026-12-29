from typing import Protocol, cast
from uuid import UUID

from django.contrib.sessions.backends.db import SessionStore
from django.contrib.sessions.models import Session
from django.core import signing
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from games.models import Game
from world_trivia.models import Answer

from lobby.models import LeaderVote, Player
from lobby.player_sessions import PLAYER_SESSIONS_KEY


class _SessionSigningConfig(Protocol):
    """SessionBase attributes used by Django's signed session decoder."""

    @property
    def key_salt(self) -> str: ...
    serializer: type


def protected_players(now) -> set[UUID]:
    store = cast(_SessionSigningConfig, SessionStore())
    protected = set()
    live = Session.objects.filter(expire_date__gt=now)
    for encoded in live.values_list("session_data", flat=True).iterator():
        # Session.get_decoded() silently returns {} for an invalid signature.
        try:
            data = signing.loads(
                encoded, salt=store.key_salt, serializer=store.serializer
            )
            mapping = data.get(PLAYER_SESSIONS_KEY, {})
            for player_id in mapping.values():
                protected.add(UUID(player_id))
        except Exception:
            raise CommandError(
                "Unreadable active session or player mapping. Cleanup aborted."
            ) from None
    return protected


class Command(BaseCommand):
    help = "Clear expired sessions and unprotected players in finished games."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Only count rows.")

    def handle(self, *args, **options):
        now = timezone.now()
        with transaction.atomic():
            protected = protected_players(now)
            players = Player.objects.filter(game__status=Game.Status.FINISHED).exclude(
                pk__in=protected
            )
            expired = Session.objects.filter(expire_date__lte=now)
            if options["dry_run"]:
                action = "would delete"
                player_count = players.count()
                answers = Answer.objects.filter(player__in=players).count()
                votes = LeaderVote.objects.filter(
                    Q(voter__in=players) | Q(candidate__in=players)
                ).count()
                sessions = expired.count()
            else:
                action = "deleted"
                _, counts = players.delete()
                player_count = counts.get(Player._meta.label, 0)
                answers = counts.get(Answer._meta.label, 0)
                votes = counts.get(LeaderVote._meta.label, 0)
                sessions, _ = expired.delete()

        self.stdout.write(
            f"{now.isoformat()} {action} players={player_count} answers={answers} "
            f"votes={votes} sessions={sessions}"
        )
