import uuid

from django.conf import settings
from django.db import models

from .fields import EncryptedTextField


class SpotifyCredential(models.Model):
    host = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="spotify_credential",
    )
    access_token = EncryptedTextField()
    refresh_token = EncryptedTextField(blank=True, default="")
    expires_at = models.PositiveBigIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"Spotify credential for {self.host_id}"


class SpotifyPlaybackJob(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        STOPPED = "STOPPED", "Stopped"
        CANCELLED = "CANCELLED", "Cancelled"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    host = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="spotify_playback_jobs",
    )
    game = models.ForeignKey(
        "games.Game",
        on_delete=models.CASCADE,
        related_name="spotify_playback_jobs",
    )
    turn = models.ForeignKey(
        "gameplay.GameTurn",
        on_delete=models.CASCADE,
        related_name="spotify_playback_jobs",
    )
    playback_started_at = models.DateTimeField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"Spotify playback job {self.pk}"
