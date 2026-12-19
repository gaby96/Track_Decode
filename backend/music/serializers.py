from urllib.parse import urlparse

from rest_framework import serializers

from .models import Genre, Track


class GenreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Genre
        fields = ("id", "name", "color")
        read_only_fields = fields


class HostGenreSerializer(serializers.ModelSerializer):
    color = serializers.RegexField(
        r"^#[0-9A-Fa-f]{6}$",
        default="#6366F1",
        error_messages={
            "invalid": "Enter a six-digit hex color such as #6366F1.",
        },
    )
    spotify_playlist_id = serializers.CharField(allow_blank=False, max_length=100)

    class Meta:
        model = Genre
        fields = (
            "id",
            "name",
            "color",
            "spotify_playlist_id",
            "is_enabled",
            "exclude_explicit",
            "created_at",
        )
        read_only_fields = ("id", "created_at")

    def validate_name(self, value: str) -> str:
        normalized_name = value.strip()
        if not normalized_name:
            raise serializers.ValidationError("Enter a genre name.")

        request = self.context.get("request")
        if request and Genre.objects.filter(
            owner=request.user,
            name__iexact=normalized_name,
        ).exclude(pk=getattr(self.instance, "pk", None)).exists():
            raise serializers.ValidationError(
                "You already have a genre with this name."
            )
        return normalized_name

    def validate_color(self, value: str) -> str:
        return value.upper()

    def validate_spotify_playlist_id(self, value: str) -> str:
        return normalize_spotify_playlist_id(value)


class GameGenreInputSerializer(serializers.ModelSerializer):
    color = serializers.RegexField(
        r"^#[0-9A-Fa-f]{6}$",
        default="#6366F1",
        error_messages={
            "invalid": "Enter a six-digit hex color such as #6366F1.",
        },
    )
    spotify_playlist_id = serializers.CharField(
        allow_blank=False,
        max_length=100,
    )

    class Meta:
        model = Genre
        fields = (
            "name",
            "color",
            "spotify_playlist_id",
            "exclude_explicit",
        )

    def validate_name(self, value: str) -> str:
        normalized_name = value.strip()
        if not normalized_name:
            raise serializers.ValidationError("Enter a genre name.")
        return normalized_name

    def validate_color(self, value: str) -> str:
        return value.upper()

    def validate_spotify_playlist_id(self, value: str) -> str:
        return normalize_spotify_playlist_id(value)


def normalize_spotify_playlist_id(value: str) -> str:
    playlist_reference = value.strip()

    if playlist_reference.startswith("spotify:playlist:"):
        playlist_reference = playlist_reference.rsplit(":", 1)[-1]
    elif "open.spotify.com" in playlist_reference:
        parsed_url = urlparse(playlist_reference)
        path_parts = [part for part in parsed_url.path.split("/") if part]
        if len(path_parts) >= 2 and path_parts[0] == "playlist":
            playlist_reference = path_parts[1]
        else:
            playlist_reference = ""

    if not playlist_reference or not playlist_reference.isalnum():
        raise serializers.ValidationError(
            "Enter a Spotify playlist ID, playlist URL, or Spotify URI."
        )

    return playlist_reference


class HostTrackSerializer(serializers.ModelSerializer):
    spotify_url = serializers.SerializerMethodField()

    class Meta:
        model = Track
        fields = (
            "id",
            "spotify_track_id",
            "spotify_uri",
            "spotify_url",
            "title",
            "artist",
            "album",
            "artwork_url",
            "duration_ms",
            "is_explicit",
        )
        read_only_fields = fields

    def get_spotify_url(self, track: Track) -> str:
        return f"https://open.spotify.com/track/{track.spotify_track_id}"
