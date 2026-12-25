<template>
  <div class="space-y-8">
    <section class="grid gap-6 rounded-[2rem] border border-white/70 bg-[var(--card-strong)] p-6 shadow-pulse backdrop-blur lg:grid-cols-[1.05fr_0.95fr] md:p-8">
      <div>
        <p class="text-sm font-medium uppercase tracking-[0.22em] text-slate-500">
          Host Dashboard
        </p>
        <h1 class="mt-2 font-display text-4xl text-ink">Create a trivia game</h1>
        <p class="mt-3 max-w-2xl text-sm leading-7 text-slate-600">
          Choose a game type, set the number of teams and rounds, then review your room.
        </p>
        <div class="mt-5 flex flex-wrap items-center gap-3 text-sm text-slate-600">
          <span class="rounded-full border border-emerald-200 bg-emerald-50 px-4 py-2 font-medium text-emerald-800">
            Signed in as {{ user?.username }}
          </span>
          <button
            :disabled="signingOut"
            class="min-h-11 cursor-pointer rounded-full border border-slate-300 bg-white px-4 py-2 font-medium text-slate-700 hover:border-slate-400 hover:bg-slate-50 focus:outline-none focus:ring-4 focus:ring-blue-100 disabled:cursor-not-allowed disabled:text-slate-400"
            type="button"
            @click="handleSignOut"
          >
            {{ signingOut ? "Signing out..." : "Sign out" }}
          </button>
        </div>
      </div>

      <form class="rounded-[1.75rem] border border-slate-200/80 bg-white/90 p-5" @submit.prevent="createGame">
        <ol class="grid grid-flow-col auto-cols-fr gap-2" aria-label="Game creation progress">
          <li
            v-for="(step, index) in creationSteps"
            :key="step.number"
            class="rounded-2xl border px-3 py-3 text-center"
            :class="step.number === currentStep
              ? 'border-ink bg-ink text-white'
              : step.number < currentStep
                ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
                : 'border-slate-200 bg-slate-50 text-slate-500'"
            :aria-current="step.number === currentStep ? 'step' : undefined"
          >
            <span class="block text-xs font-bold uppercase tracking-[0.14em]">Step {{ index + 1 }}</span>
            <span class="mt-1 block text-xs sm:text-sm">{{ step.label }}</span>
          </li>
        </ol>

        <div v-if="currentStep === 1" class="mt-6 space-y-4">
          <div>
            <h2 class="font-display text-2xl text-ink">Set up the game</h2>
            <p class="mt-1 text-sm text-slate-600">Choose the room size and how many turns each team will play.</p>
          </div>

          <label class="block space-y-2">
            <span class="text-sm font-medium text-slate-700">Game type</span>
            <select v-model="gameType" required class="w-full rounded-2xl border border-slate-300 bg-white px-4 py-3 text-sm text-ink focus:ring-4 focus:ring-blue-100">
              <option disabled value="">Select a game type</option>
              <option value="MUSIC_TRIVIA">Music Trivia</option>
              <option value="WORLD_TRIVIA">World Trivia</option>
            </select>
          </label>
          <p v-if="gameType === 'WORLD_TRIVIA'" class="text-sm text-slate-600">Everyone answers the same flag in 10 seconds. Each correct answer adds up to 1,000 points to the team.</p>

          <WorldFlagPreview v-if="gameType === 'WORLD_TRIVIA'" />

          <label class="block space-y-2">
            <span class="text-sm font-medium text-slate-700">Game name</span>
            <input
              v-model.trim="createForm.name"
              class="w-full rounded-2xl border border-slate-300 bg-white px-4 py-3 text-sm text-ink outline-none placeholder:text-slate-400 focus:border-ink focus:ring-4 focus:ring-blue-100"
              maxlength="100"
              placeholder="Friday Night Track Decode"
              type="text"
            >
          </label>

          <div class="grid gap-4 sm:grid-cols-2">
            <label class="block space-y-2">
              <span class="text-sm font-medium text-slate-700">Number of teams</span>
              <input
                v-model.number="createForm.numberOfTeams"
                class="w-full rounded-2xl border border-slate-300 bg-white px-4 py-3 text-sm text-ink outline-none focus:border-ink focus:ring-4 focus:ring-blue-100"
                max="8"
                min="2"
                type="number"
              >
            </label>

            <label class="block space-y-2">
              <span class="text-sm font-medium text-slate-700">{{ gameType === "WORLD_TRIVIA" ? "Questions" : "Rounds per team" }}</span>
              <input
                v-model.number="createForm.roundsPerTeam"
                class="w-full rounded-2xl border border-slate-300 bg-white px-4 py-3 text-sm text-ink outline-none focus:border-ink focus:ring-4 focus:ring-blue-100"
                min="1"
                type="number"
              >
            </label>
          </div>
        </div>

        <div v-else-if="currentStep === 2" class="mt-6 space-y-5">
          <div>
            <h2 class="font-display text-2xl text-ink">Choose from your genre catalog</h2>
            <p class="mt-1 text-sm leading-6 text-slate-600">
              Reuse genres from earlier games, or add a new one to your catalog. Choose at least one for this game.
            </p>
          </div>

          <div v-if="genresPending" class="rounded-2xl border border-slate-200 bg-slate-50 p-4 text-sm text-slate-600">
            Loading your genres...
          </div>
          <fieldset v-else-if="genreCatalog?.length" class="space-y-3">
            <legend class="text-xs font-bold uppercase tracking-[0.16em] text-slate-500">Your reusable genres</legend>
            <label
              v-for="genre in genreCatalog"
              :key="genre.id"
              class="flex min-h-14 cursor-pointer items-center gap-3 rounded-2xl border bg-white px-4 py-3 transition-colors"
              :class="selectedGenreIds.includes(genre.id) ? 'border-ink ring-2 ring-blue-100' : 'border-slate-200 hover:border-slate-400'"
            >
              <input
                v-model="selectedGenreIds"
                :value="genre.id"
                class="h-5 w-5 rounded border-slate-300 text-ink focus:ring-blue-500"
                type="checkbox"
              >
              <span class="h-4 w-4 shrink-0 rounded-full" :style="{ backgroundColor: genre.color }" />
              <span class="min-w-0 flex-1">
                <span class="block font-bold text-ink">{{ genre.name }}</span>
                <span class="block truncate text-xs text-slate-500">Spotify playlist {{ genre.spotify_playlist_id }}</span>
              </span>
              <span class="text-xs font-medium text-slate-500">
                {{ genre.exclude_explicit ? "Clean" : "Explicit allowed" }}
              </span>
            </label>
          </fieldset>
          <div v-else class="rounded-2xl border border-dashed border-slate-300 bg-slate-50 px-4 py-4 text-sm text-slate-600">
            Your catalog is empty. Add your first genre below and it will be available for future games.
          </div>

          <div v-if="genreDrafts.length" class="flex items-center gap-3 pt-1">
            <span class="h-px flex-1 bg-slate-200" />
            <p class="text-xs font-bold uppercase tracking-[0.16em] text-slate-500">New catalog genres</p>
            <span class="h-px flex-1 bg-slate-200" />
          </div>

          <fieldset
            v-for="(genre, index) in genreDrafts"
            :key="genre.key"
            class="rounded-2xl border border-slate-200 bg-slate-50/70 p-4"
          >
            <div class="flex items-center justify-between gap-3">
              <legend class="font-bold text-ink">New genre {{ index + 1 }}</legend>
              <button
                class="min-h-11 rounded-xl px-3 text-sm font-medium text-rose-700 hover:bg-rose-50 focus:outline-none focus:ring-4 focus:ring-rose-100"
                type="button"
                @click="removeGenre(index)"
              >
                Remove
              </button>
            </div>

            <div class="mt-4 grid gap-4 sm:grid-cols-[1fr_auto]">
              <label class="block space-y-2">
                <span class="text-sm font-medium text-slate-700">Genre name</span>
                <input
                  v-model.trim="genre.name"
                  class="w-full rounded-2xl border border-slate-300 bg-white px-4 py-3 text-sm text-ink outline-none placeholder:text-slate-400 focus:border-ink focus:ring-4 focus:ring-blue-100"
                  maxlength="50"
                  placeholder="Afrobeats"
                  type="text"
                >
              </label>

              <label class="block space-y-2">
                <span class="text-sm font-medium text-slate-700">Card color</span>
                <input
                  v-model="genre.color"
                  class="h-12 w-full min-w-20 cursor-pointer rounded-2xl border border-slate-300 bg-white p-2 sm:w-20"
                  type="color"
                >
              </label>
            </div>

            <label class="mt-4 block space-y-2">
              <span class="text-sm font-medium text-slate-700">Spotify playlist</span>
              <input
                v-model.trim="genre.spotifyPlaylist"
                class="w-full rounded-2xl border border-slate-300 bg-white px-4 py-3 text-sm text-ink outline-none placeholder:text-slate-400 focus:border-ink focus:ring-4 focus:ring-blue-100"
                placeholder="Paste a Spotify playlist link or ID"
                type="text"
              >
              <span class="block text-xs leading-5 text-slate-500">Use a playlist with enough tracks to keep every round varied.</span>
            </label>

            <label class="mt-4 flex min-h-11 cursor-pointer items-center gap-3 rounded-2xl border border-slate-200 bg-white px-4 py-3">
              <input
                v-model="genre.excludeExplicit"
                class="h-5 w-5 rounded border-slate-300 text-ink focus:ring-blue-500"
                type="checkbox"
              >
              <span>
                <span class="block text-sm font-medium text-slate-700">Exclude explicit tracks</span>
                <span class="block text-xs text-slate-500">Recommended for mixed-age groups.</span>
              </span>
            </label>
          </fieldset>

          <button
            class="min-h-11 w-full rounded-2xl border border-dashed border-slate-400 bg-white px-4 py-3 text-sm font-bold text-slate-700 hover:border-ink hover:text-ink focus:outline-none focus:ring-4 focus:ring-blue-100"
            type="button"
            @click="addGenre"
          >
            Add a New Catalog Genre
          </button>
        </div>

        <div v-else class="mt-6 space-y-5">
          <div>
            <h2 class="font-display text-2xl text-ink">Review and create</h2>
            <p class="mt-1 text-sm text-slate-600">{{ isMusic ? "Music Trivia · New genres will be saved to your catalog." : "World Trivia · 10 seconds per flag" }}</p>
          </div>

          <dl class="grid gap-3 rounded-2xl border border-slate-200 bg-slate-50 p-4 sm:grid-cols-3">
            <div>
              <dt class="text-xs uppercase tracking-[0.16em] text-slate-500">Game</dt>
              <dd class="mt-1 font-bold text-ink">{{ createForm.name }}</dd>
            </div>
            <div>
              <dt class="text-xs uppercase tracking-[0.16em] text-slate-500">Teams</dt>
              <dd class="mt-1 font-bold text-ink">{{ createForm.numberOfTeams }}</dd>
            </div>
            <div>
              <dt class="text-xs uppercase tracking-[0.16em] text-slate-500">{{ gameType === "WORLD_TRIVIA" ? "Questions" : "Rounds per team" }}</dt>
              <dd class="mt-1 font-bold text-ink">{{ createForm.roundsPerTeam }}</dd>
            </div>
          </dl>

          <div v-if="isMusic" class="space-y-2">
            <p class="text-xs font-bold uppercase tracking-[0.16em] text-slate-500">Genres</p>
            <div
              v-for="genre in reviewGenres"
              :key="genre.key"
              class="flex items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white px-4 py-3"
            >
              <div class="flex min-w-0 items-center gap-3">
                <span class="h-4 w-4 shrink-0 rounded-full" :style="{ backgroundColor: genre.color }" />
                <div class="min-w-0">
                  <p class="font-bold text-ink">{{ genre.name }}</p>
                  <p class="truncate text-xs text-slate-500">{{ genre.spotifyPlaylist }}</p>
                </div>
              </div>
              <span class="shrink-0 text-xs font-medium text-slate-500">
                {{ genre.excludeExplicit ? "Clean tracks" : "Explicit allowed" }}
              </span>
            </div>
          </div>
        </div>

        <div
          v-if="createError"
          class="mt-5 rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700"
          role="alert"
        >
          {{ createError }}
        </div>

        <div class="mt-6 flex flex-col-reverse gap-3 sm:flex-row sm:justify-between">
          <button
            v-if="currentStep > 1"
            :disabled="creating"
            class="min-h-11 rounded-2xl border border-slate-300 bg-white px-5 py-3 text-sm font-bold text-slate-700 hover:border-slate-400 focus:outline-none focus:ring-4 focus:ring-blue-100 disabled:cursor-not-allowed disabled:opacity-50"
            type="button"
            @click="previousStep"
          >
            Back
          </button>
          <button
            v-if="currentStep < 3"
            :disabled="!gameType"
            class="min-h-11 rounded-2xl bg-ink px-5 py-3 text-sm font-bold uppercase tracking-[0.18em] text-white hover:bg-slate-800 focus:outline-none focus:ring-4 focus:ring-blue-200 sm:ml-auto disabled:cursor-not-allowed disabled:opacity-50"
            type="button"
            @click="nextStep"
          >
            {{ !gameType ? "Continue" : currentStep === 1 && isMusic ? "Continue to Genres" : "Review Game" }}
          </button>
          <button
            v-else
            :disabled="creating"
            class="min-h-11 rounded-2xl bg-ink px-5 py-3 text-sm font-bold uppercase tracking-[0.18em] text-white hover:bg-slate-800 focus:outline-none focus:ring-4 focus:ring-blue-200 disabled:cursor-not-allowed disabled:bg-slate-400 sm:ml-auto"
            type="submit"
          >
            {{ creating ? "Creating Game..." : "Create Game" }}
          </button>
        </div>
      </form>
    </section>

    <div
      v-if="loadError"
      class="rounded-2xl border border-amber-200 bg-amber-50 px-5 py-4 text-sm text-amber-900"
    >
      {{ loadError }}
    </div>

    <div
      v-if="hostMessage"
      class="rounded-2xl border border-emerald-200 bg-emerald-50 px-5 py-4 text-sm text-emerald-800"
      aria-live="polite"
    >
      {{ hostMessage }}
    </div>

    <section class="space-y-5">
      <div class="flex items-center justify-between gap-4">
        <div>
          <p class="text-sm font-medium uppercase tracking-[0.22em] text-slate-500">
            Your Games
          </p>
          <h2 class="font-display text-3xl text-ink">QR-ready rooms</h2>
        </div>
        <button
          :disabled="pending"
          class="rounded-2xl border border-slate-300 bg-white px-4 py-3 text-sm font-medium text-slate-700 hover:border-slate-400 disabled:cursor-not-allowed disabled:border-slate-200 disabled:bg-slate-100 disabled:text-slate-400"
          type="button"
          @click="refreshGames"
        >
          {{ pending && games?.length ? "Refreshing..." : "Refresh" }}
        </button>
      </div>

      <div v-if="pending && !games?.length" class="rounded-2xl border border-slate-200 bg-white/80 px-5 py-4 text-sm text-slate-600">
        Loading hosted games...
      </div>

      <div
        v-else-if="!games?.length"
        class="rounded-2xl border border-dashed border-slate-300 bg-white/80 px-5 py-8 text-sm text-slate-600"
      >
        No hosted games yet. Create one above, then put its QR code on the shared screen for players to scan.
      </div>

      <div v-else class="grid gap-6">
        <JoinQrCard
          v-for="game in games"
          :key="game.id"
          :game="game"
          @game-deleted="handleGameDeleted"
          @refresh-requested="refreshGames"
        />
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import type { GameType, HostGame, HostGenre } from "~/types/game";

interface GenreDraft {
  key: number;
  name: string;
  color: string;
  spotifyPlaylist: string;
  excludeExplicit: boolean;
}

definePageMeta({ middleware: ["host-auth"] });

const { apiFetch, getErrorMessage } = useApi();
const { getCsrfToken } = useCsrfToken();
const { user, signOut } = useHostAuth();

const gameType = ref<GameType | "">("");
const isMusic = computed(() => gameType.value === "MUSIC_TRIVIA");
const creationSteps = computed(() => [
  { number: 1, label: "Game" },
  ...(isMusic.value ? [{ number: 2, label: "Genres" }] : []),
  { number: 3, label: "Review" },
]);
const genreColors = ["#6366F1", "#F59E0B", "#10B981", "#EC4899", "#3B82F6", "#8B5CF6"];
let nextGenreKey = 1;

function newGenreDraft(): GenreDraft {
  const key = nextGenreKey++;

  return {
    key,
    name: "",
    color: genreColors[(key - 1) % genreColors.length] ?? "#6366F1",
    spotifyPlaylist: "",
    excludeExplicit: true,
  };
}

const createForm = reactive({
  name: "Track Decode",
  numberOfTeams: 2,
  roundsPerTeam: 1,
});
watch(gameType, type => {
  createForm.roundsPerTeam = type === "WORLD_TRIVIA" ? 20 : 1;
});
const currentStep = ref(1);
const genreDrafts = ref<GenreDraft[]>([]);
const selectedGenreIds = ref<string[]>([]);
const creating = ref(false);
const createError = ref("");
const loadError = ref("");
const hostMessage = ref("");
const signingOut = ref(false);
let hostMessageTimeoutId: ReturnType<typeof window.setTimeout> | null = null;

useSeoMeta({
  title: "Host Dashboard",
  description: "Create quiz rooms and display QR codes for player join.",
});

const { data: games, pending, refresh } = await useAsyncData<HostGame[]>(
  "host-games",
  async () => {
    try {
      loadError.value = "";
      return await apiFetch<HostGame[]>("/games/");
    } catch (error) {
      loadError.value = getErrorMessage(
        error,
        "Host games could not be loaded. Log into the backend first.",
      );
      return [];
    }
  },
  {
    server: false,
    default: () => [],
  },
);

const {
  data: genreCatalog,
  pending: genresPending,
  refresh: refreshGenreCatalog,
} = await useAsyncData<HostGenre[]>(
  "host-genre-catalog",
  async () => {
    try {
      return await apiFetch<HostGenre[]>("/genres/");
    } catch (error) {
      loadError.value = getErrorMessage(error, "Your genre catalog could not be loaded.");
      return [];
    }
  },
  {
    server: false,
    default: () => [],
  },
);

const reviewGenres = computed(() => {
  const selected = (genreCatalog.value ?? [])
    .filter((genre) => selectedGenreIds.value.includes(genre.id))
    .map((genre) => ({
      key: `catalog-${genre.id}`,
      name: genre.name,
      color: genre.color,
      spotifyPlaylist: genre.spotify_playlist_id,
      excludeExplicit: genre.exclude_explicit,
    }));
  const drafts = genreDrafts.value.map((genre) => ({
    ...genre,
    key: `new-${genre.key}`,
  }));

  return [...selected, ...drafts];
});

async function refreshGames() {
  await refresh();
}

async function handleSignOut() {
  signingOut.value = true;
  loadError.value = "";

  try {
    await signOut();
    await navigateTo("/host/sign-in", { replace: true });
  } catch (error) {
    loadError.value = getErrorMessage(error, "You could not be signed out.");
  } finally {
    signingOut.value = false;
  }
}

onMounted(() => {
  void refreshGames();
});

function insertHostedGame(game: HostGame) {
  const existingGames = games.value ?? [];
  const remainingGames = existingGames.filter((entry) => entry.id !== game.id);

  games.value = [game, ...remainingGames];
  loadError.value = "";
}

function handleGameDeleted(gameId: string, gameName: string) {
  games.value = (games.value ?? []).filter((game) => game.id !== gameId);
  hostMessage.value = `“${gameName}” was permanently deleted.`;

  if (hostMessageTimeoutId !== null) {
    window.clearTimeout(hostMessageTimeoutId);
  }

  hostMessageTimeoutId = window.setTimeout(() => {
    hostMessage.value = "";
    hostMessageTimeoutId = null;
  }, 4500);
}

onBeforeUnmount(() => {
  if (hostMessageTimeoutId !== null) {
    window.clearTimeout(hostMessageTimeoutId);
  }
});

function addGenre() {
  genreDrafts.value.push(newGenreDraft());
}

function removeGenre(index: number) {
  genreDrafts.value.splice(index, 1);
}

function validateGameDetails(): boolean {
  if (!gameType.value) {
    createError.value = "Select a game type.";
    return false;
  }

  if (!createForm.name.trim()) {
    createError.value = "Enter a name for the game.";
    return false;
  }

  if (
    !Number.isInteger(createForm.numberOfTeams)
    || createForm.numberOfTeams < 2
    || createForm.numberOfTeams > 8
  ) {
    createError.value = "Choose between 2 and 8 teams.";
    return false;
  }

  if (!Number.isInteger(createForm.roundsPerTeam) || createForm.roundsPerTeam < 1) {
    createError.value = isMusic.value ? "Rounds per team must be at least 1." : "Choose at least one question.";
    return false;
  }

  return true;
}

function isValidSpotifyPlaylist(value: string): boolean {
  const playlist = value.trim();

  if (/^[A-Za-z0-9]+$/.test(playlist)) {
    return true;
  }

  if (/^spotify:playlist:[A-Za-z0-9]+$/.test(playlist)) {
    return true;
  }

  try {
    const url = new URL(playlist);
    const parts = url.pathname.split("/").filter(Boolean);
    return url.hostname === "open.spotify.com"
      && parts[0] === "playlist"
      && Boolean(parts[1]?.match(/^[A-Za-z0-9]+$/));
  } catch {
    return false;
  }
}

function validateGenres(): boolean {
  if (!selectedGenreIds.value.length && !genreDrafts.value.length) {
    createError.value = "Choose an existing genre or add a new one.";
    return false;
  }

  const names = new Set(
    (genreCatalog.value ?? [])
      .filter((genre) => selectedGenreIds.value.includes(genre.id))
      .map((genre) => genre.name.toLocaleLowerCase()),
  );

  for (const [index, genre] of genreDrafts.value.entries()) {
    if (!genre.name.trim()) {
      createError.value = `Enter a name for genre ${index + 1}.`;
      return false;
    }

    const normalizedName = genre.name.trim().toLocaleLowerCase();
    if (names.has(normalizedName)) {
      createError.value = `The genre name “${genre.name}” is used more than once.`;
      return false;
    }
    names.add(normalizedName);

    if (!isValidSpotifyPlaylist(genre.spotifyPlaylist)) {
      createError.value = `Add a valid Spotify playlist link or ID for ${genre.name}.`;
      return false;
    }
  }

  return true;
}

function nextStep() {
  createError.value = "";

  if (currentStep.value === 1 && !validateGameDetails()) {
    return;
  }

  if (currentStep.value === 2 && !validateGenres()) {
    return;
  }

  currentStep.value = isMusic.value ? Math.min(3, currentStep.value + 1) : 3;
}

function previousStep() {
  createError.value = "";
  currentStep.value = isMusic.value ? Math.max(1, currentStep.value - 1) : 1;
}

function resetCreateFlow() {
  gameType.value = "";
  createForm.name = "Track Decode";
  createForm.numberOfTeams = 2;
  createForm.roundsPerTeam = 1;
  genreDrafts.value = [];
  selectedGenreIds.value = [];
  currentStep.value = 1;
}

async function createGame() {
  createError.value = "";

  if (currentStep.value < 3) {
    nextStep();
    return;
  }

  if (!validateGameDetails() || (isMusic.value && !validateGenres())) {
    return;
  }

  creating.value = true;

  try {
    const createdGame = await apiFetch<HostGame>("/games/", {
        method: "POST",
      headers: {
        "X-CSRFToken": await getCsrfToken(),
      },
      body: {
        name: createForm.name.trim(),
        number_of_teams: createForm.numberOfTeams,
        rounds_per_team: createForm.roundsPerTeam,
        game_type: gameType.value,
        genre_ids: isMusic.value ? selectedGenreIds.value : [],
        new_genres: (isMusic.value ? genreDrafts.value : []).map((genre) => ({
          name: genre.name.trim(),
          color: genre.color,
          spotify_playlist_id: genre.spotifyPlaylist.trim(),
          exclude_explicit: genre.excludeExplicit,
        })),
      },
    });

    insertHostedGame(createdGame);
    await refreshGenreCatalog();
    resetCreateFlow();
  } catch (error) {
    createError.value = getErrorMessage(
      error,
      "The game could not be created. Make sure you are logged into the backend.",
    );
  } finally {
    creating.value = false;
  }
}
</script>
