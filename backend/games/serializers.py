from django.db import transaction
from game_types.models import GameType
from gameplay.serializers import (
    AwardScoreSerializer,
    GameTurnSerializer,
    ScoreEventSerializer,
)
from lobby.models import Player
from lobby.serializers import (
    LeaderVoteSubmitSerializer,
    PlayerJoinSerializer,
    PublicPlayerSerializer,
    TeamSerializer,
)
from music.models import Genre
from music.serializers import (
    GameGenreInputSerializer,
    GenreSerializer,
    HostGenreSerializer,
    HostTrackSerializer,
)
from rest_framework import serializers
from spotify.serializers import SpotifyDeviceSelectionSerializer

from .models import Game


class GameSerializer(serializers.ModelSerializer):
    host_username = serializers.CharField(source="host.username", read_only=True)
    genres = HostGenreSerializer(many=True, read_only=True)
    genre_ids = serializers.PrimaryKeyRelatedField(
        many=True,
        write_only=True,
        required=False,
        queryset=Genre.objects.none(),
    )
    new_genres = GameGenreInputSerializer(
        many=True,
        write_only=True,
        required=False,
    )

    class Meta:
        model = Game
        fields = (
            "id",
            "join_token",
            "join_code",
            "name",
            "game_type",
            "number_of_teams",
            "rounds_per_team",
            "genres",
            "genre_ids",
            "new_genres",
            "status",
            "registration_open",
            "current_round",
            "host_username",
            "spotify_device_id",
            "spotify_device_name",
            "created_at",
            "updated_at",
            "finished_at",
        )
        read_only_fields = (
            "id",
            "join_token",
            "join_code",
            "status",
            "registration_open",
            "current_round",
            "host_username",
            "created_at",
            "updated_at",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            self.fields["genre_ids"].child_relation.queryset = (
                Genre.objects.filter(owner=request.user, is_enabled=True)
            )

    def validate(self, attrs):
        selected_genres = attrs.get("genre_ids", [])
        new_genres = attrs.get("new_genres", [])
        game_type = attrs.get("game_type")
        if game_type and game_type.pk == GameType.WORLD:
            if selected_genres or new_genres:
                raise serializers.ValidationError({"genres": "World Trivia does not use genres."})
            return attrs

        if not selected_genres and not new_genres:
            raise serializers.ValidationError(
                {"genres": "Choose or add at least one genre."}
            )

        names = [genre.name.casefold() for genre in selected_genres]
        names.extend(genre["name"].casefold() for genre in new_genres)
        if len(names) != len(set(names)):
            raise serializers.ValidationError(
                {"genres": "Each selected genre must have a different name."}
            )

        request = self.context["request"]
        existing_names = {
            name.casefold()
            for name in Genre.objects.filter(owner=request.user).values_list(
                "name",
                flat=True,
            )
        }
        if any(genre["name"].casefold() in existing_names for genre in new_genres):
            raise serializers.ValidationError(
                {"new_genres": "A genre with this name already exists in your catalog."}
            )
        return attrs

    def create(self, validated_data):
        selected_genres = validated_data.pop("genre_ids", [])
        new_genres = validated_data.pop("new_genres", [])
        owner = validated_data["host"]

        with transaction.atomic():
            game = super().create(validated_data)
            created_genres = [
                Genre.objects.create(owner=owner, is_enabled=True, **genre)
                for genre in new_genres
            ]
            game.genres.set([*selected_genres, *created_genres])

        return game


class PublicGameSerializer(serializers.ModelSerializer):
    player_count = serializers.SerializerMethodField()

    class Meta:
        model = Game
        fields = (
            "join_token",
            "join_code",
            "name",
            "game_type",
            "number_of_teams",
            "rounds_per_team",
            "status",
            "registration_open",
            "player_count",
        )
        read_only_fields = fields

    def get_player_count(self, game: Game) -> int:
        return Player.objects.filter(game=game).count()


class GameRoundsPerTeamUpdateSerializer(serializers.Serializer):
    rounds_per_team = serializers.IntegerField(min_value=1)


__all__ = [
    "AwardScoreSerializer",
    "GameRoundsPerTeamUpdateSerializer",
    "GameSerializer",
    "GameTurnSerializer",
    "GenreSerializer",
    "HostTrackSerializer",
    "LeaderVoteSubmitSerializer",
    "PlayerJoinSerializer",
    "PublicGameSerializer",
    "PublicPlayerSerializer",
    "ScoreEventSerializer",
    "SpotifyDeviceSelectionSerializer",
    "TeamSerializer",
]
