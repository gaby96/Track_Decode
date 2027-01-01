<template>
  <div class="mx-auto max-w-4xl space-y-5">
    <NuxtLink to="/host" class="inline-flex items-center gap-2 text-sm font-bold text-slate-700 hover:text-ink">
      <span aria-hidden="true">←</span> Host dashboard
    </NuxtLink>

    <section class="rounded-[2rem] border border-white/80 bg-white/95 p-5 shadow-pulse sm:p-8">
      <header class="flex flex-wrap items-center justify-between gap-4">
        <div class="min-w-0">
          <p class="text-xs font-bold uppercase tracking-[0.18em] text-slate-500">
            Players <span v-if="game"> · Room {{ game.join_code }}</span>
          </p>
          <h1 class="mt-2 break-words font-display text-3xl text-ink sm:text-4xl">{{ game?.name || "Game roster" }}</h1>
        </div>
        <button type="button" class="rounded-xl border border-slate-300 px-4 py-2 text-sm font-bold hover:bg-slate-50 disabled:opacity-50"
          :disabled="loading" @click="loadRoster">Refresh</button>
      </header>

      <p v-if="message" role="alert" class="mt-5 rounded-xl bg-amber-50 p-4 text-sm text-amber-900">{{ message }}</p>
      <p v-if="!game && !message" class="mt-6 text-slate-600">Loading players…</p>
      <template v-if="game">
        <div class="mt-6 flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 pt-5">
          <p class="font-bold text-ink" aria-live="polite">
            {{ players.length }} {{ players.length === 1 ? "player" : "players" }} joined
          </p>
          <p class="text-xs text-slate-500">Updates every 4 seconds</p>
        </div>
        <div v-if="!players.length" class="mt-5 rounded-2xl bg-slate-50 p-6 text-center">
          <p class="font-bold text-ink">No players yet</p>
          <p class="mt-1 text-sm text-slate-600">Share room code <strong>{{ game.join_code }}</strong> to invite players.</p>
        </div>
        <template v-else>
          <div class="my-4 flex flex-wrap gap-3">
            <input v-model.trim="search" type="search" aria-label="Search players" placeholder="Search players"
              class="min-w-0 flex-auto rounded-xl border border-slate-300 px-4 py-3 text-base">
            <select v-model="team" aria-label="Filter by team" class="max-w-full rounded-xl border border-slate-300 bg-white px-4 py-3">
              <option value="">All teams</option>
              <option v-for="[name, count] in teams" :key="name" :value="name">{{ name }} ({{ count }})</option>
            </select>
          </div>
          <p v-if="notice" role="status" class="mb-3 text-sm text-green-800">{{ notice }}</p>
          <p v-if="!editable" class="mb-3 text-sm text-slate-600">
            <template v-if="removable">You can remove players now. To change teams, close registration and assign teams on the host dashboard.</template>
            <template v-else>Roster locked. Players can only be moved or removed before voting or gameplay starts.</template>
          </p>
          <table v-if="visible.length" class="w-full table-fixed text-left text-sm">
            <thead class="text-xs uppercase tracking-wider text-slate-500">
              <tr><th class="w-1/3 py-3">Player</th><th>Team</th><th class="hidden text-right sm:table-cell">Joined</th>
                <th class="w-1/3 text-right">Actions</th></tr>
            </thead>
            <tbody class="divide-y divide-slate-100 border-t border-slate-200">
              <tr v-for="player in visible" :key="player.id">
                <th scope="row" class="break-words py-4 pr-3 font-bold text-ink">{{ player.display_name }}</th>
                <td class="break-words pr-1 text-slate-600">{{ player.team_name || "Unassigned" }}</td>
                <td class="hidden sm:table-cell text-right tabular-nums text-slate-600">
                  <time :datetime="player.joined_at" :title="new Date(player.joined_at).toLocaleString()">
                    {{ clock.format(new Date(player.joined_at)) }}
                  </time>
                </td>
                <td class="text-right">
                  <div class="flex flex-col items-end sm:flex-row sm:justify-end sm:gap-3">
                    <button type="button" :disabled="!editable" class="disabled:text-slate-500 disabled:no-underline disabled:cursor-not-allowed py-2 pl-1 font-bold text-indigo-700 hover:underline"
                      :aria-label="`Change team for ${player.display_name}`" @click="editPlayer(player)">
                      Change team
                    </button>
                    <button type="button" :disabled="!removable" class="disabled:text-slate-500 disabled:no-underline disabled:cursor-not-allowed py-2 font-bold text-red-700 hover:underline"
                      :aria-label="`Remove ${player.display_name} from game`" @click="editPlayer(player, true)">
                      Remove
                    </button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
          <p v-else class="py-6 text-center text-slate-600">No players match these filters.</p>
        </template>
      </template>
    </section>
    <dialog ref="dialog" aria-labelledby="team-title" class="m-auto w-96 max-w-[92vw] rounded-3xl p-6 text-ink shadow-xl backdrop:bg-slate-950/50"
      @cancel="saving && $event.preventDefault()" @close="selected = undefined">
      <form v-if="selected && removing" class="space-y-4" @submit.prevent="removePlayer">
        <h2 id="team-title" class="break-words text-xl font-bold">Remove {{ selected.display_name }}?</h2>
        <p v-if="selected.team && sourceSize === 1">Move another player to {{ selected.team_name }} first. Each team needs at least one player.</p>
        <p v-else>This removes the player from this game. They can rejoin while registration is open.</p>
        <p v-if="editError" role="alert" class="text-sm text-red-700">{{ editError }}</p>
        <div class="flex justify-end gap-3">
          <button type="button" :disabled="saving" @click="dialog?.close()">Cancel</button>
          <button type="submit" class="rounded-xl bg-red-700 px-4 py-3 font-bold text-white disabled:opacity-50"
            :disabled="saving || !removable || (!!selected.team && sourceSize === 1)">
            {{ saving ? 'Removing…' : 'Remove player' }}
          </button>
        </div>
      </form>
      <form v-else-if="selected" class="space-y-4" @submit.prevent="saveTeam">
        <h2 id="team-title" class="break-words text-xl font-bold">Change team for {{ selected.display_name }}</h2>
        <p>{{ selected.team_name }} · {{ sourceSize }} players</p>
        <label class="block font-semibold">Destination team
          <select v-model="destination" required :disabled="saving" @change="partner = ''"
            class="mt-1 w-full rounded-xl border p-3">
            <option disabled value="">Choose a team</option>
            <option v-for="group in destinations" :key="group.id" :value="group.id">
              {{ group.name }} ({{ group.members.length }})
            </option>
          </select>
        </label>
        <label v-if="target" class="block font-semibold">Move or swap
          <select v-model="partner" :disabled="saving" :required="sourceSize === 1" class="mt-1 w-full rounded-xl border p-3">
            <option value="" :disabled="sourceSize === 1">{{ sourceSize === 1 ? 'Choose a player to swap' : 'Move without swapping' }}</option>
            <option v-for="person in target.members" :key="person.id" :value="person.id">Swap with {{ person.display_name }}</option>
          </select>
        </label>
        <p v-if="sourceSize === 1" class="text-sm">Swap players to keep both teams populated.</p>
        <p v-if="editError" role="alert" class="text-sm text-red-700">{{ editError }}</p>
        <div class="flex justify-end gap-3">
          <button type="button" :disabled="saving" @click="dialog?.close()">Cancel</button>
          <button type="submit" class="rounded-xl bg-indigo-700 px-4 py-3 font-bold text-white disabled:opacity-50"
            :disabled="saving || !editable || !target || (!partner && sourceSize === 1)">
            {{ saving ? 'Saving…' : partner ? 'Confirm swap' : 'Confirm move' }}
          </button>
        </div>
      </form>
    </dialog>
  </div>
</template>

<script setup lang="ts">
import type { HostGame, PublicPlayer } from "~/types/game";

definePageMeta({ middleware: ["host-auth"], key: route => route.path });
const route = useRoute();
const gameId = String(route.params.gameId);
const { getCsrfToken } = useCsrfToken();
const { apiFetch, getErrorMessage } = useApi();
const game = ref<HostGame>();
const players = ref<PublicPlayer[]>([]);
const search = ref("");
const team = ref("");
const message = ref("");
const loading = ref(false);
const clock = new Intl.DateTimeFormat(undefined, { hour: "2-digit", minute: "2-digit" });
const teams = computed(() => {
  const counts = new Map<string, number>();
  for (const player of players.value) {
    const name = player.team_name || "Unassigned";
    counts.set(name, (counts.get(name) || 0) + 1);
  }
  return counts;
});
const visible = computed(() => players.value.filter(player =>
  (!team.value || (player.team_name || "Unassigned") === team.value)
  && player.display_name.toLowerCase().includes(search.value.toLowerCase())
));

const dialog = ref<HTMLDialogElement>();
const selected = ref<PublicPlayer>();
const destination = ref("");
const partner = ref("");
const saving = ref(false);
const notice = ref("");
const editError = ref("");
const editable = computed(() => game.value?.status === "TEAMS_ASSIGNED" && !game.value.registration_open);
const sourceSize = computed(() => players.value.filter(p => p.team === selected.value?.team).length);
const destinations = computed(() => {
  const groups = new Map<string, { id: string; name: string; members: PublicPlayer[] }>();
  for (const player of players.value) {
    if (!player.team || player.team === selected.value?.team) continue;
    const id = String(player.team);
    const group = groups.get(id) ?? { id, name: player.team_name || "", members: [] as PublicPlayer[] };
    group.members.push(player);
    groups.set(id, group);
  }
  return [...groups.values()];
});
const target = computed(() => destinations.value.find(group => group.id === destination.value));

const removing = ref(false);
const removable = computed(() => editable.value || game.value?.status === "LOBBY_OPEN" || game.value?.status === "LOBBY_CLOSED");

async function removePlayer() {
  const player = selected.value;
  if (!player || saving.value || !removable.value || (player.team && sourceSize.value === 1)) return;
  saving.value = true;
  editError.value = "";
  try {
    await apiFetch(`/games/${gameId}/players/${player.id}/`, {
      method: "DELETE",
      query: { source_team_id: player.team || "" },
      headers: { "X-CSRFToken": await getCsrfToken() },
    });
    players.value = players.value.filter(p => p.id !== player.id);
    notice.value = `${player.display_name} removed.`;
    dialog.value?.close();
  } catch (error) {
    editError.value = getErrorMessage(error, "Could not remove player.");
  } finally {
    saving.value = false;
    await loadRoster();
  }
}

async function editPlayer(player: PublicPlayer, remove = false) {
  removing.value = remove;
  selected.value = player;
  destination.value = partner.value = notice.value = editError.value = "";
  await nextTick();
  dialog.value?.showModal();
}

async function saveTeam() {
  const player = selected.value;
  if (!player || !target.value || saving.value || !editable.value) return;
  saving.value = true;
  editError.value = "";
  try {
    await apiFetch(`/games/${gameId}/players/${player.id}/team/`, {
      method: "PATCH",
      headers: { "X-CSRFToken": await getCsrfToken() },
      body: {
        source_team_id: player.team,
        team_id: destination.value,
        swap_player_id: partner.value || undefined,
      },
    });
    notice.value = partner.value ? "Players swapped." : "Player moved.";
    dialog.value?.close();
  } catch (error) {
    editError.value = getErrorMessage(error, "Could not change teams.");
  } finally {
    saving.value = false;
    await loadRoster();
  }
}

const controller = new AbortController();
async function loadRoster() {
  if (loading.value || saving.value || document.hidden) return;
  loading.value = true;
  try {
    const options = { signal: controller.signal };
    if (!game.value || ["LOBBY_OPEN", "LOBBY_CLOSED", "TEAMS_ASSIGNED"].includes(game.value.status)) {
      const rooms = await apiFetch<HostGame[]>("/games/", options);
      game.value = rooms.find(room => room.id === gameId);
      if (!game.value) {
        message.value = "Game unavailable. Check the room or sign in as its host.";
        return;
      }
    }
    players.value = await apiFetch<PublicPlayer[]>(`/games/${gameId}/players/`, options);
    if (dialog.value?.open && selected.value && !saving.value && (!(removing.value ? removable.value : editable.value) ||
      !players.value.some(p => p.id === selected.value?.id && p.team === selected.value?.team))) {
      dialog.value?.close();
      message.value = "The roster changed or editing closed. Check the updated roster.";
      return;
    }
    if (!teams.value.has(team.value)) team.value = "";
    message.value = "";
  } catch (error) {
    if (controller.signal.aborted) return;
    const status = (error as { statusCode?: number }).statusCode;
    if (status === 401 || status === 403) {
      players.value = [];
      game.value = undefined;
      await navigateTo({ path: "/host/sign-in", query: { redirect: route.fullPath } });
      return;
    }
    message.value = "Couldn’t refresh the roster. Retrying shortly.";
  } finally {
    loading.value = false;
  }
}

let timer: number;
onMounted(() => {
  void loadRoster();
  timer = window.setInterval(loadRoster, 4000);
  document.addEventListener("visibilitychange", loadRoster);
});
onBeforeUnmount(() => {
  controller.abort();
  window.clearInterval(timer);
  document.removeEventListener("visibilitychange", loadRoster);
});
</script>
