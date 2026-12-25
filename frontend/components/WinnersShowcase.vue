<template>
  <section class="winner-shell overflow-hidden rounded-[2rem] border border-white/80 bg-[var(--card-strong)] p-4 shadow-pulse sm:p-6 md:p-8">
    <div class="relative z-10">
      <div class="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div class="min-w-0">
          <p class="text-sm font-medium uppercase tracking-[0.22em] text-amber-700">
            Final Results
          </p>
          <h2 class="mt-2 font-display text-3xl text-ink sm:text-4xl">
            {{ title }}
          </h2>
          <p class="mt-3 max-w-2xl text-sm leading-7 text-slate-600">
            {{ world ? "Every player’s points count toward their team total." : "Every team has completed every round. The board is locked and the winners are in." }}
          </p>
        </div>
      </div>

      <GameArena v-if="standings.length" :standings="standings" />

      <div class="mt-8 min-w-0 rounded-[1.75rem] border border-slate-200/80 bg-white/88 p-4 sm:p-5">
        <p class="text-xs uppercase tracking-[0.22em] text-slate-500">Final Ranking</p>

        <div class="mt-6 space-y-3">
          <article
            v-for="entry in props.standings"
            :key="entry.id"
            class="ranking-card flex items-center gap-3 rounded-[1.35rem] border bg-white px-4 py-4 sm:gap-4"
            :style="rankingCardStyle(entry)"
          >
            <div class="placement" :class="{ rendered: medalImages[entry.rank - 1] || medalImages[3] }">
              <img v-if="medalImages.length" :src="medalImages[entry.rank - 1] || medalImages[3]" alt="" />
              <span><span class="sr-only">Position </span>{{ ordinalLabel(entry.rank) }}</span>
            </div>
            <div class="min-w-0 flex-1">
              <p class="break-words text-base font-bold leading-6 text-ink sm:text-lg">
                {{ entry.name }}
              </p>
              <p class="mt-1 text-sm font-bold text-slate-700">
                {{ entry.total_points }} points
              </p>
              <p class="mt-1 break-words text-sm text-slate-600">
                {{ world ? `${entry.players.length} ${entry.players.length === 1 ? "player" : "players"}` : `Leader: ${entry.leader?.display_name || "No leader"}` }}
              </p>
            </div>
          </article>
        </div>
      </div>

      <div
        v-if="$slots.actions"
        class="mt-6 rounded-[1.5rem] border border-slate-200/80 bg-white/88 p-4 sm:p-5"
      >
        <slot name="actions" />
      </div>
    </div>
  </section>
</template>

<script setup lang="ts">
import { ordinalLabel } from "~/lib/ordinalLabel";
import type { StandingsEntry } from "~/types/game";

const props = defineProps<{
  world?: boolean;
  finishedAt: string | null;
  standings: StandingsEntry[];
  winners: StandingsEntry[];
}>();

const medalImages = shallowRef<string[]>([]);
onMounted(async () => {
  try {
    const { renderMedals } = await import("~/lib/medals");
    medalImages.value = renderMedals();
  } catch {
    // The accessible CSS badge remains usable without WebGL.
  }
});

const title = computed(() => (
  props.winners.length === 1 ? "We Have a Winner" : "Shared Victory"
));

function rankingCardStyle(entry: StandingsEntry) {
  return {
    borderColor: `${entry.color}55`,
    boxShadow: `0 14px 30px ${entry.color}18`,
    background: `linear-gradient(135deg, ${entry.color}12 0%, rgba(255,255,255,0.96) 38%)`,
  };
}
</script>

<style scoped>
.placement {
  position: relative;
  display: grid;
  place-items: center;
  flex: none;
  width: clamp(4rem, 12cqw, 5rem);
  aspect-ratio: 1;
  color: white;
  font-size: 1.05rem;
  font-weight: 900;
  letter-spacing: -0.04em;
  background: radial-gradient(circle, #17233a 49%, #cbd5e1 50% 60%, transparent 61%);
  filter: drop-shadow(0 5px 4px #17233a26);
}

.placement.rendered { background: none; }
.placement img { position: absolute; width: 100%; }
.placement > span { position: relative; }

@media (prefers-reduced-motion: no-preference) {
  .placement img { animation: settle 650ms ease-out; }
  .placement { transition: transform 250ms ease; }
  .ranking-card:hover .placement { transform: translateY(-2px) rotate(-5deg); }
  @keyframes settle {
    from { transform: perspective(240px) rotateY(-72deg); }
    70% { transform: perspective(240px) rotateY(12deg); }
    to { transform: perspective(240px) rotateY(0); }
  }
}

.winner-shell {
  position: relative;
  container-name: winner-shell;
  container-type: inline-size;
}
</style>
