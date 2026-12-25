<template>
  <section class="rounded-[2rem] bg-white p-5 sm:p-8">
    <h2 class="font-display text-2xl text-ink">Player contributions</h2>
    <p class="mb-4 text-sm text-slate-600">Best time counts correct answers only.</p>
    <table class="w-full text-right text-sm tabular-nums text-ink">
      <thead><tr class="text-slate-500">
        <th class="text-left">Player</th><th>Correct</th><th>Best</th><th>Points</th>
      </tr></thead>
      <tbody>
        <tr v-for="player in question.players" :key="player.id" class="border-t border-slate-200">
          <th class="max-w-24 break-words py-3 text-left">{{ player.name }}
            <span class="block font-normal text-slate-500">{{ player.team }}</span>
          </th>
          <td>{{ player.correct }}/{{ question.number }}</td>
          <td>{{ player.best_ms == null ? "—" : (player.best_ms / 1000).toFixed(2) + "s" }}</td>
          <td class="font-bold">{{ player.points.toLocaleString() }}</td>
        </tr>
      </tbody>
    </table>
  </section>
</template>
<script setup lang="ts">
import type { WorldQuestion } from "~/types/game";
defineProps<{ question: WorldQuestion }>();
</script>
