<template>
  <section ref="stage" class="arena" aria-label="Game arena">
    <canvas ref="canvas" aria-hidden="true" />
    <div class="screen" aria-live="polite">
      <slot name="screen">
      <small>{{ !turn ? "Final results" : turn.answer ? "Answer revealed" : `Round ${turn.round_number}` }}</small>
      <strong>{{ turn ? turn.answer?.title || turn.team.name : champions.length > 1 ? "Shared victory" : champions[0]?.name }}</strong>
      <span>{{ turn ? turn.answer?.artist || (turn.status === "ACTIVE" ? "Choose a genre" : turn.genre?.name || "On stage") : champions.length > 1 ? champions.map(t => t.name).join(" · ") : "Champion" }}</span>
      </slot>
    </div>
    <div v-for="(team, i) in podium" :key="team.id" class="label"
      :style="{ left: slot(i) + '%', bottom: (100 * (1 + height(team.rank) / 2) / 9) + '%', borderColor: team.color }">
      <b>{{ team.name }}</b>
      <span>{{ team.total_points }} pts</span>
    </div>
  </section>
</template>

<script setup lang="ts">
import type { CurrentTurn, StandingsEntry } from "~/types/game";

const props = defineProps<{ standings: StandingsEntry[]; turn?: CurrentTurn | null }>();
const champions = computed(() => props.standings.filter(t => t.rank === 1));
const podium = computed(() => {
  const teams = props.standings.slice(0, 3);
  return teams.length === 3 ? [teams[1], teams[0], teams[2]] : teams;
});
const slot = (i: number) => 50 + (i - (podium.value.length - 1) / 2) * 29;
const height = (rank: number) => 3.35 - (rank - 1) * 0.6;
const layout = computed(() => podium.value.map((t, i) => ({
  x: (slot(i) - 50) * 0.16, height: height(t.rank), color: t.color,
})));
const canvas = ref<HTMLCanvasElement>();
const stage = ref<HTMLElement>();
let dispose: (() => void) | undefined;
let stop: (() => void) | undefined;

onMounted(async () => {
  try {
    const { createArena } = await import("~/lib/arena");
    if (!canvas.value || !stage.value) return;
    const scene = createArena(canvas.value);
    if (!scene) return;
    dispose = scene.dispose;
    stop = watch(() => JSON.stringify(layout.value), () => scene.update(layout.value), { immediate: true });
    stage.value.classList.add("ready");
  } catch {
    // Keep the text screen and team labels available without WebGL.
  }
});
onBeforeUnmount(() => { stop?.(); dispose?.(); });
</script>

<style scoped>
.arena {
  position: relative; isolation: isolate; overflow: hidden; container-type: inline-size;
  aspect-ratio: 16/9; width: 100%; max-width: 58rem; margin: 1.25rem auto;
  border-radius: 1.4rem; color: white; text-align: center;
  background: radial-gradient(ellipse at 50% 65%, #55349b, #101437 59%, #050819);
}
canvas { position: absolute; inset: 0; width: 100%; height: 100%; }
.screen, .label { position: absolute; display: grid; grid-template-columns: minmax(0, 1fr); align-content: center; }
.screen {
  inset: 7% 18% 55%; padding: 0 3%; border: 1px solid #95eeff;
  border-radius: 1.6cqw; background: linear-gradient(155deg,#20275c,#090d23 75%);
  box-shadow: 0 0 3cqw #4cfaff55, inset 0 0 2cqw #688aff55;
}
small { color: #87faff; font-size: max(9px,1.55cqw); letter-spacing: .18em; text-transform: uppercase; }
strong { font-size: 4.3cqw; line-height: 1.3; }
.screen span { font-size: max(10px,2.4cqw); color: #ddd6ff; }
.label {
  width: 25%; transform: translate(-50%,50%); background: #10152e;
  border-top: 3px solid; border-radius: 1cqw; padding: 1cqw;
  font-size: max(10px,2.35cqw); line-height: 1.35;
}
.ready .label { background: transparent; border: 0; padding: 0; }
.label span { font-size: max(9px,2cqw); color: #d3e2ff; }
strong, b, span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
</style>
