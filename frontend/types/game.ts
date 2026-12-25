export type GameType = "MUSIC_TRIVIA" | "WORLD_TRIVIA";

export interface PublicGame {
  game_type: GameType;
  join_token: string;
  join_code: string;
  name: string;
  number_of_teams: number;
  rounds_per_team: number;
  status: string;
  registration_open: boolean;
  player_count: number;
}

export interface HostGenre {
  id: string;
  name: string;
  color: string;
  spotify_playlist_id: string;
  is_enabled: boolean;
  exclude_explicit: boolean;
  created_at: string;
}

export interface HostGame {
  game_type: GameType;
  id: string;
  join_token: string;
  join_code: string;
  name: string;
  number_of_teams: number;
  rounds_per_team: number;
  genres: HostGenre[];
  status: string;
  registration_open: boolean;
  current_round: number;
  host_username: string;
  spotify_device_id: string;
  spotify_device_name: string;
  created_at: string;
  updated_at: string;
  finished_at: string | null;
}

export interface PublicPlayer {
  id: string;
  display_name: string;
  team: string | null;
  team_name: string | null;
  is_connected: boolean;
  joined_at: string;
}

export interface PlayerJoinResponse {
  player: PublicPlayer;
}

export interface PlayerSessionStateResponse {
  player: PublicPlayer;
}

export interface TeamLeader {
  id: string;
  display_name: string;
}

export interface TeamMember {
  id: string;
  display_name: string;
}

export interface StandingsEntry {
  id: string;
  name: string;
  color: string;
  position: number;
  leader: TeamLeader | null;
  players: TeamMember[];
  total_points: number;
  rank: number;
}

export interface CurrentTurn {
  id: string;
  round_number: number;
  turn_position: number;
  status: string;
  team: {
    id: string;
    name: string;
    color: string;
  };
  genre: {
    id: string;
    name: string;
    color: string;
  } | null;
  track_ready: boolean;
  answer?: {
    title: string;
    artist: string;
    album: string;
    artwork_url: string;
  };
}

export interface GameStateResponse {
  world?: WorldQuestion | null;
  game: {
    game_type: GameType;
    id: string;
    join_token: string;
    name: string;
    status: string;
    registration_open: boolean;
    number_of_teams: number;
    rounds_per_team: number;
    current_round: number;
    finished_at: string | null;
  };
  current_turn: CurrentTurn | null;
  standings: StandingsEntry[];
}

export interface VotingCandidatesResponse {
  game_status: string;
  team: {
    id: string;
    name: string;
    color: string;
  };
  player: PublicPlayer;
  candidates: PublicPlayer[];
  team_player_count: number;
  has_voted: boolean;
  requires_vote: boolean;
}

export interface StoredPlayerSession {
  player: PublicPlayer;
}

export interface WorldQuestion {
  id: string;
  number: number;
  flag_url: string;
  options: string[];
  server_time: string;
  opens_at: string;
  closes_at: string;
  advance_at: string;
  answered: number;
  can_play: boolean;
  choice: number | null;
  revealed: boolean;
  correct_index?: number;
  points?: number;
  fastest_fingers?: Array<{ name: string; points: number }>;
  players?: Array<{
    id: string;
    name: string;
    team: string;
    points: number;
    correct: number;
    best_ms: number | null;
  }>;
}
