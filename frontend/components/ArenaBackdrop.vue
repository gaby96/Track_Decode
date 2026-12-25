<template>
  <div class="arena-backdrop" aria-hidden="true">
    <canvas ref="canvas" />
  </div>
</template>

<script setup lang="ts">
const canvas = ref<HTMLCanvasElement>();
let dispose: (() => void) | undefined;

onMounted(async () => {
  try {
    const { createArena } = await import("~/lib/arena");
    if (canvas.value) dispose = createArena(canvas.value, true)?.dispose;
  } catch {
    // The static stage lighting remains visible if WebGL is unavailable.
  }
});
onBeforeUnmount(() => dispose?.());
</script>

<style scoped>
.arena-backdrop {
  position: fixed;
  inset: 0;
  pointer-events: none;
  background:
    radial-gradient(ellipse at 0 42%, #103d61, transparent 48%),
    radial-gradient(ellipse at 100% 52%, #482481, transparent 50%),
    linear-gradient(#06091b, #1d1647 75%, #06091b);
}
canvas {
  width: 100%;
  height: 100%;
  opacity: .7;
  mask-image: linear-gradient(#0005, #000 32%, #0009 88%, #0004);
}
</style>
