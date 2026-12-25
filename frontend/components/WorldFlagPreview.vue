<template>
  <div class="flex items-center gap-4 rounded-2xl bg-slate-50 p-4 text-sm text-slate-700" aria-live="polite">
    <template v-if="sample">
      <img v-if="!imageFailed" :src="sample.flag_url" :alt="sample.name"
        class="h-12 w-20 object-contain" @error="imageFailed = true">
      <div>
        <p class="font-bold">{{ countries?.length }} countries and territories</p>
        <p>{{ imageFailed ? "Flag preview unavailable" : sample.name }} ·
          <a class="underline" :href="flagSource" target="_blank" rel="noopener">FlagCDN</a>
        </p>
      </div>
    </template>
    <template v-else-if="error">
      Country list unavailable.
      <button type="button" class="font-bold underline" @click="refresh()">Retry</button>
    </template>
    <span v-else>Loading flags…</span>
  </div>
</template>

<script setup lang="ts">
interface Country {
  code: string;
  name: string;
  flag_url: string;
}

const { apiFetch } = useApi();
const imageFailed = ref(false);
const { data: countries, error, refresh } = useAsyncData(
  "world-trivia-countries",
  () => apiFetch<Country[]>("/world-trivia/countries/"),
  { server: false },
);
const sample = computed(() => countries.value?.find(c => c.code === "gh") ?? countries.value?.[0]);
const flagSource = computed(() => sample.value ? new URL("../", sample.value.flag_url).href : undefined);
</script>
