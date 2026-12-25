<template>
  <NuxtPage v-if="route.path === resultsRoute" />
  <div v-else class="mx-auto max-w-6xl space-y-5">
    <header class="flex flex-wrap items-center justify-between gap-3 border-b border-white/20 pb-4">
      <h1 class="min-w-0 break-words font-display text-3xl text-white sm:text-4xl">
        {{ state?.game.name || "Loading room" }}
      </h1>
      <div class="flex flex-wrap items-center gap-3">
        <StatusBadge v-if="state" :status="state.game.status" />
        <span role="status" class="inline-flex items-center gap-2 text-sm font-medium text-slate-100">
          <span class="h-2 w-2 rounded-full" :class="socketState === 'live' ? 'bg-emerald-500' : 'bg-amber-500'" />
          {{ socketLabel }}
        </span>
      </div>
    </header>

    <div v-if="loadError" class="rounded-2xl border border-rose-200 bg-rose-50 px-5 py-4 text-sm text-rose-700">
      {{ loadError }}
    </div>

    <div class="grid items-start gap-5" :class="{
      'lg:grid-cols-[minmax(0,1fr)_21rem]': !isFinished && (storedSession || votingPanelVisible || leaderActionVisible),
    }">
      <div class="mx-auto grid w-full min-w-0 max-w-5xl gap-5">
        <GameArena class="!my-0" v-if="!isFinished && state?.current_turn" :turn="state.current_turn" :standings="state.standings" />

        <WinnersShowcase v-if="isFinished" :world="!!state?.world" :finished-at="state?.game.finished_at || null"
          :standings="state?.standings || []" :winners="winningTeams">
          <template v-if="isHostForCurrentGame" #actions>
            <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <p class="text-xs uppercase tracking-[0.18em] text-slate-500">Host Actions</p>
                <p class="mt-2 text-sm text-slate-600">
                  Restart the room and return everyone to the lobby.
                </p>
              </div>
              <button :disabled="restartingGame || !state"
                class="rounded-2xl bg-ink px-5 py-3 text-sm font-bold uppercase tracking-[0.18em] text-white hover:bg-slate-800 disabled:cursor-not-allowed disabled:bg-slate-400"
                type="button" @click="restartGame">
                {{ restartingGame ? "Restarting..." : "Restart Game" }}
              </button>
            </div>
          </template>
        </WinnersShowcase>

        <WorldRound v-else-if="state?.world" :key="state.world.id"
          :question="state.world" :standings="state.standings" :total="state.game.rounds_per_team"
          :send-answer="sendWorldAnswer" @refresh="refreshRealtimeState" />
        <section v-else-if="state?.game.game_type === 'WORLD_TRIVIA'" class="rounded-3xl bg-white p-6">
          <h2 class="font-display text-2xl">World Trivia</h2>
          <p class="mt-2">Watch for the flag. Choose one country in ten seconds. Every correct answer adds to your team’s score.</p>
          <p class="mt-3 font-bold">Waiting for the host to start…</p>
        </section>
        <CurrentTurnPanel v-else :turn="state?.current_turn || null" />

      </div>

      <aside v-if="storedSession || votingPanelVisible || leaderActionVisible" class="grid min-w-0 gap-5">
        <section v-if="votingPanelVisible"
          class="motion-rise rounded-[2rem] border border-white/70 bg-[var(--card)] p-5 shadow-pulse backdrop-blur">
          <div class="flex flex-wrap items-center justify-between gap-3">
            <div>
              <p class="text-sm font-medium uppercase tracking-[0.22em] text-slate-500">
                Leader Voting
              </p>
              <h2 class="font-display text-3xl text-ink">Vote inside your team</h2>
            </div>
            <StatusBadge status="VOTING_OPEN" />
          </div>

          <div v-if="candidatesPending" class="mt-5 text-sm text-slate-600">
            Loading team candidates...
          </div>
          <div v-else-if="candidateError"
            class="mt-5 rounded-2xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">
            {{ candidateError }}
          </div>
          <form v-else-if="candidateData" class="mt-5 space-y-4" @submit.prevent="submitVote">
            <div class="grid gap-3">
              <label v-for="candidate in candidateData.candidates" :key="candidate.id"
                class="flex items-center justify-between rounded-[1.5rem] border border-slate-200 bg-white/90 px-4 py-4"
                :class="candidateData.has_voted ? 'cursor-not-allowed opacity-70' : 'cursor-pointer hover:border-ink'">
                <div>
                  <p class="text-base font-bold text-ink">{{ candidate.display_name }}</p>
                  <p class="text-sm text-slate-500">{{ candidate.team_name }}</p>
                </div>
                <input v-model="selectedCandidateId" :value="candidate.id" :disabled="candidateData.has_voted"
                  class="h-4 w-4 accent-ink" name="candidate" type="radio">
              </label>
            </div>

            <div v-if="candidateData.has_voted"
              class="rounded-2xl border border-sky-200 bg-sky-50 px-4 py-3 text-sm text-sky-800">
              Your vote has already been recorded and can no longer be changed.
            </div>

            <div v-if="voteMessage"
              class="rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
              {{ voteMessage }}
            </div>

            <button :disabled="submittingVote || !selectedCandidateId || candidateData.has_voted"
              class="rounded-2xl bg-ink px-5 py-3 text-sm font-bold uppercase tracking-[0.18em] text-white hover:bg-slate-800 disabled:cursor-not-allowed disabled:bg-slate-400"
              type="submit">
              {{
                candidateData.has_voted
                  ? "Vote Submitted"
                  : submittingVote
                    ? "Saving Vote..."
                    : "Submit Vote"
              }}
            </button>
          </form>
        </section>

        <section v-if="leaderActionVisible"
          class="motion-rise rounded-[2rem] border border-amber-200 bg-amber-50 p-5 shadow-pulse">
          <p class="text-sm font-medium uppercase tracking-[0.22em] text-amber-700">
            Leader Action
          </p>
          <h2 class="mt-2 font-display text-3xl text-ink">Spin the genre</h2>
          <p class="mt-3 max-w-2xl text-sm leading-7 text-slate-700">
            {{ leaderActionHint }}
          </p>

          <div v-if="spinMessage"
            class="mt-5 rounded-2xl border border-amber-200 bg-white/70 px-4 py-3 text-sm text-amber-800">
            {{ spinMessage }}
          </div>

          <button :disabled="spinningGenre || !canSpinGenre || !state?.current_turn"
            class="mt-5 rounded-2xl bg-amber-500 px-5 py-3 text-sm font-bold uppercase tracking-[0.18em] text-white hover:bg-amber-600 disabled:cursor-not-allowed disabled:bg-amber-300"
            type="button" @click="spinGenre">
            {{ spinningGenre ? "Selecting..." : "Spin Genre" }}
          </button>
        </section>

        <section v-if="storedSession"
          class="motion-rise rounded-[2rem] border border-white/70 bg-white/90 p-5 shadow-pulse backdrop-blur">
          <p class="text-sm font-medium uppercase tracking-[0.22em] text-slate-500">
            Your Seat
          </p>
          <div class="mt-4 flex flex-wrap items-start justify-between gap-4">
            <div>
              <h2 class="font-display text-3xl text-ink">
                {{ storedSession.player.display_name }}
              </h2>
              <p class="mt-2 text-sm text-slate-600">
                {{ playerTeamLabel }}
              </p>
            </div>

            <div v-if="playerTeam" class="rounded-[1.5rem] border px-4 py-3 text-sm font-bold" :style="{
              borderColor: playerTeam.color,
              color: playerTeam.color,
              backgroundColor: `${playerTeam.color}12`,
            }">
              {{ playerTeam.name }}
            </div>
          </div>

          <div v-if="playerTeam?.players.length"
            class="mt-5 rounded-[1.5rem] border border-slate-200/80 bg-slate-50/85 p-4">
            <p class="text-xs uppercase tracking-[0.18em] text-slate-500">
              Team Members
            </p>
            <div class="mt-3 flex flex-wrap gap-2">
              <div v-for="member in playerTeam.players" :key="member.id"
                class="rounded-2xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-700">
                <span class="font-semibold text-ink">{{ member.display_name }}</span>
                <span v-if="state?.game.game_type !== 'WORLD_TRIVIA' && playerTeam.leader?.id === member.id"
                  class="ml-2 text-xs font-bold uppercase tracking-[0.14em] text-amber-600">
                  Leader
                </span>
              </div>
            </div>
          </div>
        </section>
      </aside>
    </div>
  </div>
</template>

<script setup lang="ts">
import type {
  GameStateResponse,
  HostGame,
  PlayerSessionStateResponse,
  StoredPlayerSession,
  VotingCandidatesResponse,
} from "~/types/game";

const route = useRoute();
const config = useRuntimeConfig();
const { apiFetch, getErrorMessage } = useApi();
const { getCsrfToken } = useCsrfToken();
const joinToken = computed(() => String(route.params.joinToken));
const resultsRoute = computed(() => `/game/${joinToken.value}/results`);
const playerSession = usePlayerSession(joinToken.value);

const loadError = ref("");
const socketState = ref<"connecting" | "live" | "offline">("connecting");
const storedSession = ref<StoredPlayerSession | null>(null);
const candidateData = ref<VotingCandidatesResponse | null>(null);
const candidateError = ref("");
const candidatesPending = ref(false);
let refreshInProgress = false;
const selectedCandidateId = ref("");
const submittingVote = ref(false);
const voteMessage = ref("");
const spinningGenre = ref(false);
const spinMessage = ref("");
const restartingGame = ref(false);
const isHostForCurrentGame = ref(false);
let socket: WebSocket | null = null;
let reconnectTimeoutId: ReturnType<typeof window.setTimeout> | null = null;
let statePollIntervalId: ReturnType<typeof window.setInterval> | null = null;
let isMounted = false;
let latestVotingRequestId = 0;

const STATE_POLL_INTERVAL_MS = 20_000;

useSeoMeta({
  title: `Game ${joinToken.value}`,
});

const { data: state, refresh } = await useAsyncData<GameStateResponse>(
  `game-state-${joinToken.value}`,
  async () => {
    try {
      loadError.value = "";
      return await apiFetch(`/games/${joinToken.value}/state/`);
    } catch (error) {
      loadError.value = getErrorMessage(
        error,
        "The public game state could not be loaded.",
      );
      throw error;
    }
  },
);

const socketLabel = computed(() => {
  if (socketState.value === "live") {
    return "Live";
  }

  if (socketState.value === "connecting") {
    return "Connecting";
  }

  return "Offline";
});

const playerTeam = computed(() => {
  if (!storedSession.value?.player.team || !state.value) {
    return null;
  }

  return state.value.standings.find(
    (entry) => entry.id === String(storedSession.value?.player.team),
  ) || null;
});
const playerTeamLabel = computed(() => {
  if (!storedSession.value) {
    return "";
  }

  if (!storedSession.value.player.team_name) {
    return "You have not been assigned to a team yet.";
  }

  if (state.value?.game.game_type === "WORLD_TRIVIA") {
    return `${playerTeam.value?.total_points ?? 0} team points`;
  }

  if (
    playerTeam.value?.leader?.id
    && playerTeam.value.leader.id === storedSession.value.player.id
  ) {
    return `You are on ${storedSession.value.player.team_name} and you are the elected leader.`;
  }

  return `You are on ${storedSession.value.player.team_name}.`;
});

const isFinished = computed(() => (
  state.value?.game.status === "FINISHED"
));

const websocketOrigin = computed(() => {
  const configuredOrigin = config.public.wsOrigin.trim();

  if (configuredOrigin) {
    return configuredOrigin.replace(/\/$/, "");
  }

  return config.public.backendOrigin
    .replace(/^http/i, "ws")
    .replace(/\/$/, "");
});

const winningTeams = computed(() => (
  (state.value?.standings || []).filter((entry) => entry.rank === 1)
));

const votingPanelVisible = computed(() => (
  !!storedSession.value
  && state.value?.game.status === "VOTING_OPEN"
  && (
    candidatesPending.value
    || !!candidateError.value
    || candidateData.value?.requires_vote === true
  )
));

const canSpinGenre = computed(() => {
  const currentTurn = state.value?.current_turn;
  const session = storedSession.value;
  const leader = playerTeam.value?.leader;

  return !!(
    currentTurn
    && session
    && state.value?.game.status === "IN_PROGRESS"
    && currentTurn.status === "ACTIVE"
    && String(session.player.team) === currentTurn.team.id
    && leader?.id === session.player.id
  );
});
const leaderActionVisible = computed(() => {
  const currentTurn = state.value?.current_turn;
  const session = storedSession.value;

  return !!(
    currentTurn
    && session
    && state.value?.game.status === "IN_PROGRESS"
    && currentTurn.status === "ACTIVE"
    && String(session.player.team) === currentTurn.team.id
  );
});
const leaderActionHint = computed(() => {
  const currentTurn = state.value?.current_turn;
  const session = storedSession.value;

  if (!currentTurn) {
    return "Waiting for the next active turn.";
  }

  if (canSpinGenre.value) {
    return "You are the elected leader for the active team. This action asks the backend to select the genre.";
  }

  if (!session) {
    return "Join the room to see who can select the genre for this turn.";
  }

  if (String(session.player.team) !== currentTurn.team.id) {
    return `${currentTurn.team.name} is up now. Their leader will select the genre.`;
  }

  if (playerTeam.value?.leader?.id) {
    return `${playerTeam.value.leader.display_name} is your team's leader and must select the genre for this turn.`;
  }

  return "Waiting for the active team's leader to select the genre.";
});

async function refreshHostAccess() {
  try {
    const hostGames = await apiFetch<HostGame[]>("/games/");
    isHostForCurrentGame.value = hostGames.some(
      (game) => game.join_token === joinToken.value,
    );
  } catch {
    isHostForCurrentGame.value = false;
  }
}

onMounted(async () => {
  isMounted = true;
  storedSession.value = playerSession.read();
  await refreshHostAccess();
  await refreshPlayerSession();
  await refreshVotingPanel();
  connectSocket();

  document.addEventListener("visibilitychange", handleVisibilityChange);

  statePollIntervalId = window.setInterval(() => {
    void refreshRealtimeState();
  }, state.value?.game.game_type === "WORLD_TRIVIA" ? 2500 : STATE_POLL_INTERVAL_MS);
});

onBeforeUnmount(() => {
  isMounted = false;
  document.removeEventListener("visibilitychange", handleVisibilityChange);
  if (statePollIntervalId !== null) {
    window.clearInterval(statePollIntervalId);
    statePollIntervalId = null;
  }
  if (reconnectTimeoutId !== null) {
    window.clearTimeout(reconnectTimeoutId);
    reconnectTimeoutId = null;
  }
  socket?.close();
  socket = null;
});

function handleVisibilityChange() {
  if (document.visibilityState === "visible") {
    void refreshRealtimeState();
  }
}

watch(
  () => state.value?.game.status,
  async (status, previousStatus) => {
    if (
      status === "FINISHED"
      && route.path !== resultsRoute.value
    ) {
      void navigateTo(resultsRoute.value, {
        replace: true,
      });
    }

    if (status !== previousStatus) {
      await refreshVotingPanel();
    }
  },
  { immediate: true },
);

async function refreshVotingPanel() {
  if (!storedSession.value || state.value?.game.status !== "VOTING_OPEN") {
    candidateData.value = null;
    candidateError.value = "";
    candidatesPending.value = false;
    selectedCandidateId.value = "";
    voteMessage.value = "";
    return;
  }

  const requestId = ++latestVotingRequestId;
  const hasCandidateData = candidateData.value !== null;

  if (!hasCandidateData) {
    candidatesPending.value = true;
  }

  try {
    const response = await apiFetch<VotingCandidatesResponse>(
      `/games/join/${joinToken.value}/voting/candidates/`,
      {
        method: "GET",
      },
    );

    if (requestId !== latestVotingRequestId) {
      return;
    }

    candidateData.value = response;
    candidateError.value = "";

    if (!response.candidates.some((candidate) => candidate.id === selectedCandidateId.value)) {
      selectedCandidateId.value = "";
    }
  } catch (error) {
    if (requestId !== latestVotingRequestId) {
      return;
    }

    candidateError.value = getErrorMessage(
      error,
      "Your voting panel could not be loaded.",
    );
  } finally {
    if (requestId === latestVotingRequestId) {
      candidatesPending.value = false;
    }
  }
}

async function refreshPlayerSession() {

  try {
    const response = await apiFetch<PlayerSessionStateResponse>(
      `/games/join/${joinToken.value}/session/`,
      {
        method: "GET",
      },
    );

    const updatedSession: StoredPlayerSession = {
      player: response.player,
    };

    storedSession.value = updatedSession;
    playerSession.write(updatedSession);
  } catch {
    storedSession.value = null;
    playerSession.clear();
  }
}

async function sendWorldAnswer(question_id: string, choice: number): Promise<number> {
  const channel = socket;
  if (channel?.readyState === WebSocket.OPEN) {
    const receipt = await new Promise<number | null>((resolve) => {
      function finish(value: number | null) {
        window.clearTimeout(timeout);
        channel!.removeEventListener("message", receive);
        resolve(value);
      }
      function receive(event: MessageEvent) {
        const data = JSON.parse(event.data);
        if (data.type === "world.receipt" && data.question_id === question_id) {
          finish(data.choice ?? null);
        }
      }
      const timeout = window.setTimeout(() => finish(null), 900);
      channel.addEventListener("message", receive);
      channel.send(JSON.stringify({ type: "world.answer", question_id, choice }));
    });
    if (receipt !== null) return receipt;
  }
  // An HTTP retry returns the original choice if the socket receipt was lost.
  const result = await apiFetch<{ choice: number }>(`/world-trivia/${joinToken.value}/answers/`, {
    method: "POST",
    headers: { "X-CSRFToken": await getCsrfToken() },
    body: { question_id, choice },
  });
  return result.choice;
}

function connectSocket() {
  if (reconnectTimeoutId !== null) {
    window.clearTimeout(reconnectTimeoutId);
    reconnectTimeoutId = null;
  }

  socketState.value = "connecting";
  const endpoint = new URL(`${websocketOrigin.value}/ws/games/${joinToken.value}/`);
  // In local development the host can use loopback while players use the LAN address.
  if (endpoint.port === "8000" && location.port === "3000") endpoint.hostname = location.hostname;
  socket = new WebSocket(endpoint);

  socket.addEventListener("open", () => {
    socketState.value = "live";
    void refreshRealtimeState();
  });

  socket.addEventListener("close", () => {
    socketState.value = "offline";
    scheduleSocketReconnect();
  });

  socket.addEventListener("error", () => {
    socketState.value = "offline";
  });

  socket.addEventListener("message", async (event) => {
    const payload = JSON.parse(event.data) as {
      type?: string;
      data?: Record<string, unknown>;
    };

    if (payload.type === "world.receipt") return;
    if (payload.type === "world.question") {
      await refresh();
      return;
    }
    if (payload.type === "connection.ready") {
      return;
    }

    applyRealtimeEvent(payload);
    await refreshRealtimeState();
  });
}

function scheduleSocketReconnect() {
  if (!isMounted || reconnectTimeoutId !== null) {
    return;
  }

  reconnectTimeoutId = window.setTimeout(() => {
    reconnectTimeoutId = null;
    connectSocket();
  }, 1500);
}

function applyRealtimeEvent(payload: {
  type?: string;
  data?: Record<string, unknown>;
}) {
  if (!state.value || !payload.type) {
    return;
  }

  const applyActiveTurnSnapshot = (activeTurn: Record<string, unknown>) => {
    const activeTeam = activeTurn.team;
    const activeGenre = activeTurn.genre;

    state.value = {
      ...state.value,
      game: {
        ...state.value.game,
        status: "IN_PROGRESS",
        current_round: Number(payload.data?.current_round || activeTurn.round_number || state.value.game.current_round || 1),
      },
      current_turn: {
        id: String(activeTurn.id || ""),
        round_number: Number(activeTurn.round_number || 1),
        turn_position: Number(activeTurn.turn_position || 1),
        status: String(activeTurn.status || "ACTIVE"),
        team: {
          id: String((activeTeam as Record<string, unknown> | undefined)?.id || ""),
          name: String((activeTeam as Record<string, unknown> | undefined)?.name || ""),
          color: String((activeTeam as Record<string, unknown> | undefined)?.color || ""),
        },
        genre: (
          typeof activeGenre === "object" && activeGenre !== null
            ? {
                id: String((activeGenre as Record<string, unknown>).id || ""),
                name: String((activeGenre as Record<string, unknown>).name || ""),
                color: String((activeGenre as Record<string, unknown>).color || ""),
              }
            : null
        ),
        track_ready: false,
      },
    };
  };

  if (payload.type === "answer.revealed") {
    const answer = payload.data?.answer;

    if (
      state.value.current_turn
      && typeof answer === "object"
      && answer !== null
    ) {
      state.value = {
        ...state.value,
        current_turn: {
          ...state.value.current_turn,
          status: "ANSWER_REVEALED",
          answer: {
            title: String((answer as Record<string, unknown>).title || ""),
            artist: String((answer as Record<string, unknown>).artist || ""),
            album: String((answer as Record<string, unknown>).album || ""),
            artwork_url: String((answer as Record<string, unknown>).artwork_url || ""),
          },
        },
      };
    }

    return;
  }

  if (payload.type === "game.started") {
    const activeTurn = payload.data?.active_turn;

    if (
      typeof activeTurn === "object"
      && activeTurn !== null
    ) {
      applyActiveTurnSnapshot(activeTurn as Record<string, unknown>);
    }

    return;
  }

  if (payload.type === "turn.advanced" || payload.type === "round.started") {
    const activeTurn = payload.data?.active_turn;

    if (
      typeof activeTurn === "object"
      && activeTurn !== null
    ) {
      applyActiveTurnSnapshot(activeTurn as Record<string, unknown>);
    }
  }
}

async function refreshRealtimeState() {
  if (refreshInProgress) {
    return;
  }
  refreshInProgress = true;
  try {
    await refresh();
    await refreshPlayerSession();
    await refreshVotingPanel();
  } finally {
    refreshInProgress = false;
  }
}

async function submitVote() {
  if (!storedSession.value || !selectedCandidateId.value) {
    return;
  }

  submittingVote.value = true;
  voteMessage.value = "";
  candidateError.value = "";

  try {
    const response = await apiFetch<{
      detail: string;
    }>(`/games/join/${joinToken.value}/voting/`, {
      method: "POST",
      headers: {
        "X-CSRFToken": await getCsrfToken(),
      },
      body: {
        candidate_id: selectedCandidateId.value,
      },
    });

    voteMessage.value = response.detail;
    await refreshVotingPanel();
  } catch (error) {
    candidateError.value = getErrorMessage(
      error,
      "Your vote could not be saved.",
    );
  } finally {
    submittingVote.value = false;
  }
}

async function restartGame() {
  if (!state.value || restartingGame.value || !isHostForCurrentGame.value) {
    return;
  }

  restartingGame.value = true;

  try {
    await apiFetch(`/games/${state.value.game.id}/restart/`, {
      method: "POST",
      headers: {
        "X-CSRFToken": await getCsrfToken(),
      },
    });

    await refresh();
    await refreshPlayerSession();
    await refreshVotingPanel();
    await navigateTo(`/game/${joinToken.value}`, {
      replace: true,
    });
  } catch (error) {
    loadError.value = getErrorMessage(
      error,
      "The game could not be restarted.",
    );
  } finally {
    restartingGame.value = false;
  }
}

async function spinGenre() {
  if (!storedSession.value || !state.value?.current_turn) {
    return;
  }

  spinningGenre.value = true;
  spinMessage.value = "";

  try {
    const response = await apiFetch<{
      genre: {
        name: string;
      };
    }>(
      `/games/join/${joinToken.value}/turns/${state.value.current_turn.id}/genre/`,
      {
        method: "POST",
        headers: {
          "X-CSRFToken": await getCsrfToken(),
        },
      },
    );

    spinMessage.value = `Genre selected: ${response.genre.name}`;
    await refresh();
  } catch (error) {
    spinMessage.value = getErrorMessage(
      error,
      "The backend rejected the genre selection.",
    );
  } finally {
    spinningGenre.value = false;
  }
}
</script>
