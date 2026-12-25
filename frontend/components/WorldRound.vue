<template>
  <section class="rounded-[1.75rem] bg-slate-950 p-3 text-white shadow-pulse sm:p-5" aria-label="Name the country">
    <header class="flex items-center justify-between gap-2 px-1">
      <div>
        <p class="text-xs font-bold uppercase tracking-widest text-cyan-300">Flag {{ question.number }} / {{ total }}</p>
        <h2 class="font-display text-xl sm:text-2xl">Name the country</h2>
      </div>
      <span class="rounded-xl bg-white/10 px-3 py-2 font-bold tabular-nums" :class="{ 'text-amber-300': seconds <= 3 }">
        {{ question.revealed ? "Reveal" : seconds + "s" }}
      </span>
    </header>
    <div class="mt-3 h-1 overflow-hidden rounded bg-white/15">
      <div class="h-full bg-cyan-300" :style="{ width: progress + '%' }" />
    </div>
    <GameArena :standings="standings" class="!my-3">
      <template #screen>
        <div class="flag-screen">
          <img v-show="!waiting && !failed" :src="question.flag_url" alt="Mystery flag"
            fetchpriority="high" @error="failed = true">
          <strong v-if="waiting">Get ready · {{ seconds }}</strong>
          <a v-else-if="failed" class="underline" :href="question.flag_url" target="_blank" rel="noopener">Open flag</a>
        </div>
      </template>
    </GameArena>
    <div class="grid grid-cols-2 gap-2 sm:gap-3">
      <button v-for="(country, i) in question.options" :key="i" type="button"
        class="option" :class="{ picked: selected === i, right: question.correct_index === i,
          wrong: question.revealed && selected === i && question.correct_index !== i }"
        :disabled="!playable || selected !== null || waiting || expired || question.revealed"
        :aria-pressed="selected === i" @click="choose(i)">
        <span>{{ question.correct_index === i ? "✓" : "ABCD"[i] }}</span>
        {{ waiting ? "…" : country }}
      </button>
    </div>
    <div class="mt-4 text-center text-sm text-slate-200" aria-live="polite">
      <template v-if="question.revealed">
        <p class="text-base font-bold text-emerald-300">{{ question.options[question.correct_index ?? 0] }}</p>
        <p v-if="playable">{{ selected === null ? "Time’s up" : question.points ? "Correct" : "Incorrect" }}
          · +{{ question.points }} points
        </p>
        <section v-if="question.fastest_fingers?.length" class="mt-3 border-t border-white/15 pt-3">
          <h3 class="text-xs font-bold uppercase tracking-widest text-amber-200">Fastest fingers</h3>
          <ol class="mx-auto mt-2 max-w-md space-y-1">
            <li v-for="(player, index) in question.fastest_fingers" :key="player.name"
              class="flex items-center gap-3 rounded-xl bg-white/5 px-3 py-2 text-left">
              <span class="w-7 shrink-0 font-bold" :class="['text-amber-200', 'text-slate-300', 'text-orange-300'][index]">
                {{ ordinalLabel(index + 1) }}
              </span>
              <span class="min-w-0 flex-1 break-words font-semibold text-white">{{ player.name }}</span>
              <span class="shrink-0 font-bold tabular-nums text-cyan-200">{{ player.points.toLocaleString() }} pts</span>
            </li>
          </ol>
        </section>
        <p v-else>No correct answers this time.</p>
        <p class="mt-3 text-xs font-bold uppercase tracking-wider text-cyan-200">
          {{ question.number >= total ? "Final results" : "Next flag" }}
          {{ advanceSeconds ? `in ${advanceSeconds}s` : "coming up" }}
        </p>
      </template>
      <p v-else-if="expired">Revealing the answer…</p>
      <p v-else-if="error" class="text-rose-300">{{ error }}</p>
      <p v-else-if="pending">Sending answer…</p>
      <p v-else-if="selected !== null">Answer locked. Results appear when time runs out.</p>
      <p v-else-if="playable">One tap locks your answer. Faster correct answers earn more points.</p>
      <p v-else>{{ question.answered }} / {{ playerCount }} answered · Play on your own device</p>
    </div>
  </section>
</template>

<script setup lang="ts">
import { ordinalLabel } from "~/lib/ordinalLabel";
import type { StandingsEntry, WorldQuestion } from "~/types/game";

const props = defineProps<{
  question: WorldQuestion;
  standings: StandingsEntry[];
  total: number;
  sendAnswer?: (id: string, choice: number) => Promise<number>;
}>();
const emit = defineEmits<{ refresh: [] }>();
const playable = computed(() => !!props.sendAnswer && props.question.can_play);
const playerCount = computed(() => props.standings.reduce((n, t) => n + t.players.length, 0));
const localChoice = ref<number | null>(null);
const selected = computed(() => props.question.choice ?? localChoice.value);
const pending = ref(false);
const failed = ref(false);
const error = ref("");
const opens = Date.parse(props.question.opens_at);
const closes = Date.parse(props.question.closes_at);
const now = ref(Date.parse(props.question.server_time));
const advanceSeconds = computed(() => Math.max(0, Math.ceil((Date.parse(props.question.advance_at) - now.value) / 1000)));
const waiting = computed(() => now.value < opens && !props.question.revealed);
const expired = computed(() => now.value >= closes);
const seconds = computed(() => Math.max(0, Math.ceil(((waiting.value ? opens : closes) - now.value) / 1000)));
const progress = computed(() => Math.min(100, Math.max(0, (closes - now.value) * 100 / (closes - opens))));
let offset = now.value - Date.now();
watch(() => props.question.server_time, time => {
  offset = Date.parse(time) - Date.now();
  now.value = Date.now() + offset;
});
let timer: number | undefined;
onMounted(() => {
  let retryAt = 0;
  timer = window.setInterval(() => {
    now.value = Date.now() + offset;
    if (props.question.revealed) return;
    if (expired.value && now.value >= retryAt) {
      retryAt = now.value + 1000;
      emit("refresh");
    }
  }, 80);
});
onBeforeUnmount(() => window.clearInterval(timer));

async function choose(index: number) {
  if (!props.sendAnswer || selected.value !== null || expired.value || waiting.value) return;
  localChoice.value = index;
  pending.value = true;
  error.value = "";
  try {
    localChoice.value = await props.sendAnswer(props.question.id, index);
  } catch {
    localChoice.value = null;
    error.value = "Could not confirm your answer. Try again.";
    emit("refresh");
  } finally {
    pending.value = false;
  }
}
</script>

<style scoped>
.flag-screen { display: grid; place-items: center; height: 18cqw; font-size: 4cqw; }
.flag-screen img { height: 100%; max-height: 18cqw; width: 100%; object-fit: contain; }
.option {
  display: flex; align-items: center; text-align: left; gap: .55rem;
  padding: .8rem; min-height: 4rem; border-radius: 1rem; border: 2px solid #ffffff20;
  background: #192441; font-weight: 700; font-size: clamp(.85rem, 2vw, 1rem); overflow-wrap: anywhere;
}
.option span { display: grid; place-items: center; flex: none; width: 1.65rem; height: 1.65rem; border-radius: 50%; background: #ffffff19; }
.picked { border-color: #67e8f9; background: #15435d; }
.right { background: #05604e; border-color: #6ee7b7; }
.wrong { background: #76233b; border-color: #fda4af; }
</style>
