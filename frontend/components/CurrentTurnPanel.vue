<template>
  <section
    class="motion-rise rounded-[2rem] border border-white/70 bg-[var(--card-strong)] p-5 shadow-pulse backdrop-blur"
  >
    <div v-if="turn" class="space-y-4">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <h2 class="flex min-w-0 items-center gap-3 font-display text-2xl text-ink">
          <span class="h-4 w-4 shrink-0 rounded-full" :style="{ backgroundColor: turn.team.color }" />
          <span class="break-words">{{ turn.team.name }}</span>
        </h2>
        <StatusBadge :status="turn.status" />
      </div>
      <dl class="grid grid-cols-[auto_auto_1fr] divide-x divide-slate-200 border-t border-slate-200 pt-4 text-sm">
        <div class="pr-4 sm:pr-8">
          <dt class="text-slate-500">Round</dt>
          <dd class="font-bold text-ink">{{ turn.round_number }}</dd>
        </div>
        <div class="px-4 sm:px-8">
          <dt class="text-slate-500">Turn</dt>
          <dd class="font-bold text-ink">{{ turn.turn_position }}</dd>
        </div>
        <div class="min-w-0 pl-4 sm:pl-8">
          <dt class="text-slate-500">Genre</dt>
          <dd class="break-words font-bold text-ink">{{ turn.status === "ACTIVE" ? "Waiting" : turn.genre?.name || "Waiting" }}</dd>
        </div>
      </dl>

      <Transition name="reveal" mode="out-in">
        <div
          v-if="turn.answer"
          key="answer"
          class="grid gap-4 rounded-[1.75rem] border border-indigo-200 bg-indigo-50 p-5 md:grid-cols-[120px_1fr]"
        >
          <img
            v-if="turn.answer.artwork_url"
            :src="turn.answer.artwork_url"
            :alt="`${turn.answer.title} artwork`"
            class="h-28 w-28 rounded-2xl object-cover shadow-md"
          >
          <div>
            <p class="text-xs uppercase tracking-[0.2em] text-indigo-500">Answer Revealed</p>
            <h3 class="mt-2 text-2xl font-bold text-ink">{{ turn.answer.title }}</h3>
            <p class="mt-1 text-base text-slate-700">{{ turn.answer.artist }}</p>
            <p class="mt-2 text-sm text-slate-500">{{ turn.answer.album }}</p>
          </div>
        </div>
      </Transition>
    </div>

    <div v-else class="rounded-[1.75rem] border border-dashed border-slate-300 bg-white/80 p-6 text-slate-600">
      The game has no active turn yet.
    </div>
  </section>
</template>

<script setup lang="ts">
import type { CurrentTurn } from "~/types/game";

defineProps<{
  turn: CurrentTurn | null;
}>();
</script>
