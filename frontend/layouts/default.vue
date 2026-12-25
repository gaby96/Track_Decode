<template>
  <div class="relative min-h-screen overflow-hidden">
    <ArenaBackdrop v-if="inGame" />
    <template v-else>
      <div
        class="pointer-events-none absolute inset-0 bg-grid bg-[length:28px_28px] opacity-40"
      />
      <div
        class="pointer-events-none absolute left-[-6rem] top-16 h-48 w-48 rounded-full bg-aurora/20 blur-3xl"
      />
      <div
        class="pointer-events-none absolute right-[-4rem] top-40 h-56 w-56 rounded-full bg-ember/20 blur-3xl"
      />
    </template>

    <header class="relative z-10 mx-auto flex w-full max-w-7xl items-center justify-between px-6 py-6 md:px-10">
      <NuxtLink to="/" class="inline-flex items-center gap-3">
        <div
          class="flex h-11 w-11 items-center justify-center rounded-2xl bg-ink text-sm font-bold text-white shadow-pulse"
        >
          TD
        </div>
        <div>
          <p class="font-display text-xl" :class="inGame ? 'text-white' : 'text-ink'">Track Decode</p>
        </div>
      </NuxtLink>
    </header>

    <main class="relative z-10 mx-auto w-full max-w-7xl px-6 pb-16 md:px-10">
      <slot />
    </main>
  </div>
</template>

<script setup lang="ts">
import ArenaBackdrop from "~/components/ArenaBackdrop.vue";
const route = useRoute();
const inGame = computed(() => route.path.startsWith("/game/"));
</script>
