"""Compatibility exports for entity-focused API view modules.

New code should import from the focused modules directly. These re-exports keep
existing URL configuration and third-party imports stable.
"""

import random
import secrets

import httpx
from gameplay.game_turn_views import (
    PLAYBACK_CLIP_DURATION_SECONDS,
    AdvanceTurnView,
    RevealAnswerView,
    StartTrackPlaybackView,
    StopTrackPlaybackView,
)
from gameplay.score_event_views import AwardScoreView, PublicLeaderboardView
from lobby.leader_vote_views import (
    CloseVotingView,
    OpenVotingView,
    SubmitLeaderVoteView,
    TeamVotingCandidatesView,
)
from lobby.player_views import (
    HostPlayerListView,
    PlayerJoinView,
    PlayerSessionDetailView,
)
from lobby.team_views import AssignTeamsView
from music.genre_views import SelectRandomGenreView
from music.track_views import PrepareRandomTrackView
from spotify.tasks import stop_spotify_playback
from spotify.views import (
    SelectSpotifyDeviceView,
    SpotifyCallbackView,
    SpotifyDeviceListView,
    SpotifyLoginView,
    SpotifyStatusView,
)

from .game_views import (
    CloseRegistrationView,
    FinishGameView,
    GameDeleteView,
    GameListCreateView,
    GameStateView,
    PublicGameByCodeDetailView,
    PublicGameDetailView,
    RestartGameView,
    StartGameView,
    StartNextRoundView,
    UpdateGameRoundsView,
)
from .system_views import CsrfTokenView, HealthcheckView

__all__ = [
    # Compatibility targets for existing test patches.
    "httpx",
    "random",
    "secrets",
    "stop_spotify_playback",
    "AdvanceTurnView",
    "AssignTeamsView",
    "AwardScoreView",
    "CloseRegistrationView",
    "CloseVotingView",
    "CsrfTokenView",
    "FinishGameView",
    "GameDeleteView",
    "GameListCreateView",
    "GameStateView",
    "HealthcheckView",
    "HostPlayerListView",
    "OpenVotingView",
    "PLAYBACK_CLIP_DURATION_SECONDS",
    "PlayerJoinView",
    "PlayerSessionDetailView",
    "PrepareRandomTrackView",
    "PublicGameByCodeDetailView",
    "PublicGameDetailView",
    "PublicLeaderboardView",
    "RestartGameView",
    "RevealAnswerView",
    "SelectRandomGenreView",
    "SelectSpotifyDeviceView",
    "SpotifyCallbackView",
    "SpotifyDeviceListView",
    "SpotifyLoginView",
    "SpotifyStatusView",
    "StartGameView",
    "StartNextRoundView",
    "StartTrackPlaybackView",
    "StopTrackPlaybackView",
    "SubmitLeaderVoteView",
    "TeamVotingCandidatesView",
    "UpdateGameRoundsView",
]
