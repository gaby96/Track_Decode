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
            Every team has completed every round. The board is locked and the winners are in.
          </p>
        </div>
      </div>

      <div class="winner-content-grid mt-8 grid gap-5">
        <div class="winner-list-grid grid gap-4">
          <article
            v-for="(winner, index) in winners"
            :key="winner.id"
            class="winner-card min-w-0 rounded-[1.75rem] border bg-white/90 p-4 sm:p-5"
            :style="winnerCardStyle(winner)"
          >
            <div class="flex flex-wrap items-start justify-between gap-3">
              <div class="min-w-0 flex-1">
                <p class="text-xs uppercase tracking-[0.22em] text-slate-500">
                  {{ winners.length === 1 ? "Champion" : `Co-Champion ${index + 1}` }}
                </p>
                <h3 class="mt-2 break-words text-2xl font-bold text-ink sm:text-3xl">{{ winner.name }}</h3>
              </div>
              <div class="winner-badge">
                ★
              </div>
            </div>

            <div class="winner-stats-grid mt-6 grid gap-3">
              <div class="rounded-2xl bg-slate-50 px-4 py-3">
                <p class="text-xs uppercase tracking-[0.18em] text-slate-500">Points</p>
                <p class="mt-1 text-2xl font-bold text-ink">{{ winner.total_points }}</p>
              </div>
              <div class="rounded-2xl bg-slate-50 px-4 py-3">
                <p class="text-xs uppercase tracking-[0.18em] text-slate-500">Leader</p>
                <p class="mt-1 break-words text-sm font-semibold text-slate-700">
                  {{ winner.leader?.display_name || "No leader" }}
                </p>
              </div>
            </div>
          </article>
        </div>

        <div class="min-w-0 rounded-[1.75rem] border border-slate-200/80 bg-white/88 p-4 sm:p-5">
          <p class="text-xs uppercase tracking-[0.22em] text-slate-500">Final Ranking</p>

          <div class="mt-6 space-y-3">
            <article
              v-for="(entry, index) in props.standings"
              :key="entry.id"
              class="ranking-card flex items-start gap-3 rounded-[1.35rem] border bg-white px-4 py-4 sm:gap-4"
              :style="rankingCardStyle(entry)"
            >
              <div
                class="flex h-12 w-12 flex-shrink-0 items-center justify-center rounded-2xl text-lg font-black text-white shadow-sm"
                :style="{ backgroundColor: entry.color }"
              >
                {{ ordinalLabel(index + 1) }}
              </div>
              <div class="min-w-0 flex-1">
                <p class="break-words text-base font-bold leading-6 text-ink sm:text-lg">
                  {{ entry.name }}
                </p>
                <p class="mt-1 text-sm text-slate-500">
                  Rank {{ entry.rank }} · Position {{ entry.position }} · {{ entry.total_points }} points
                </p>
                <p class="mt-1 break-words text-sm text-slate-600">
                  Leader: {{ entry.leader?.display_name || "No leader" }}
                </p>
              </div>
            </article>
          </div>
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
import type { StandingsEntry } from "~/types/game";

const props = defineProps<{
  finishedAt: string | null;
  standings: StandingsEntry[];
  winners: StandingsEntry[];
}>();

const title = computed(() => (
  props.winners.length === 1 ? "We Have a Winner" : "Shared Victory"
));

function winnerCardStyle(entry: StandingsEntry) {
  return {
    borderColor: `${entry.color}55`,
    boxShadow: `0 18px 40px ${entry.color}1f`,
  };
}

function rankingCardStyle(entry: StandingsEntry) {
  return {
    borderColor: `${entry.color}55`,
    boxShadow: `0 14px 30px ${entry.color}18`,
    background: `linear-gradient(135deg, ${entry.color}12 0%, rgba(255,255,255,0.96) 38%)`,
  };
}

function ordinalLabel(position: number) {
  const mod10 = position % 10;
  const mod100 = position % 100;

  if (mod10 === 1 && mod100 !== 11) {
    return `${position}st`;
  }

  if (mod10 === 2 && mod100 !== 12) {
    return `${position}nd`;
  }

  if (mod10 === 3 && mod100 !== 13) {
    return `${position}rd`;
  }

  return `${position}th`;
}
</script>

<style scoped>
.winner-shell {
  position: relative;
  container-name: winner-shell;
  container-type: inline-size;
}

.winner-stats-grid {
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 9rem), 1fr));
}

.winner-card {
  position: relative;
  overflow: hidden;
}

.winner-badge {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 2.75rem;
  height: 2.75rem;
  flex-shrink: 0;
  border-radius: 9999px;
  background: linear-gradient(135deg, #fbbf24, #f97316);
  color: white;
  font-size: 1.2rem;
  box-shadow: 0 16px 28px rgba(249, 115, 22, 0.28);
}

@media (min-width: 768px) {
  .winner-badge {
    width: 3rem;
    height: 3rem;
    font-size: 1.35rem;
  }
}

@container winner-shell (min-width: 64rem) {
  .winner-content-grid {
    grid-template-columns: minmax(0, 1.15fr) minmax(20rem, 0.85fr);
  }

  .winner-list-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
