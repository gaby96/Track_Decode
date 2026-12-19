<template>
  <div class="grid gap-8 lg:grid-cols-[1.15fr_0.85fr]">
    <section class="motion-rise space-y-6 rounded-[2.5rem] border border-white/70 bg-[var(--card-strong)] p-8 shadow-pulse backdrop-blur md:p-12">
      <div class="space-y-4">
        <h1 class="max-w-3xl font-display text-5xl leading-tight text-ink md:text-6xl">
          Team up. Decode the track. Climb the leaderboard.
        </h1>
        <p class="max-w-2xl text-lg leading-8 text-slate-600">
          Join a live music quiz, get placed on a team, and vote for your team
          leader. When your turn comes, spin for a genre, listen to the clip,
          and name the song and artist before the answer is revealed.
        </p>
      </div>

      <div class="motion-stagger grid gap-4 md:grid-cols-3">
        <div class="rounded-[1.75rem] border border-slate-200/70 bg-white/85 p-5">
          <p class="text-xs uppercase tracking-[0.18em] text-slate-500">Step 1</p>
          <p class="mt-2 text-lg font-bold text-ink">Join your team</p>
          <p class="mt-2 text-sm text-slate-600">Scan the host's QR code or enter the room code, choose a name, and join the game.</p>
        </div>
        <div class="rounded-[1.75rem] border border-slate-200/70 bg-white/85 p-5">
          <p class="text-xs uppercase tracking-[0.18em] text-slate-500">Step 2</p>
          <p class="mt-2 text-lg font-bold text-ink">Vote and spin</p>
          <p class="mt-2 text-sm text-slate-600">Vote for your team leader. On your team's turn, the leader spins to choose a random genre.</p>
        </div>
        <div class="rounded-[1.75rem] border border-slate-200/70 bg-white/85 p-5">
          <p class="text-xs uppercase tracking-[0.18em] text-slate-500">Step 3</p>
          <p class="mt-2 text-lg font-bold text-ink">Guess and score</p>
          <p class="mt-2 text-sm text-slate-600">Name the song or artist for 1 point, or get both for 3. Every score updates the live standings.</p>
        </div>
      </div>
    </section>

    <section class="motion-rise motion-rise-delay-1 space-y-6">
      <div class="rounded-[2rem] border border-white/70 bg-[var(--card)] p-6 shadow-pulse backdrop-blur md:p-8">
        <p class="text-sm font-medium uppercase tracking-[0.22em] text-slate-500">
          Ready to play?
        </p>
        <h2 class="mt-2 font-display text-3xl text-ink">Join the game</h2>
        <p class="mt-3 text-sm leading-7 text-slate-600">
          Enter the six-character room code shown on the host's screen. If you
          received an invite token instead, you can paste that here too.
        </p>

        <form class="mt-6 space-y-4" @submit.prevent="goToJoinPage">
          <label class="block space-y-2">
            <span class="text-sm font-medium text-slate-700">Room code or invite token</span>
            <input
              v-model.trim="joinIdentifier"
              class="w-full rounded-2xl border border-slate-300 bg-white px-4 py-3 text-sm text-ink outline-none ring-0 placeholder:text-slate-400 focus:border-ink"
              name="join-identifier"
              placeholder="For example, 7K9Q2M"
              type="text"
            >
          </label>
          <div
            v-if="joinError"
            class="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700"
          >
            {{ joinError }}
          </div>
          <button
            :disabled="joining"
            class="w-full rounded-2xl bg-ink px-5 py-3 text-sm font-bold uppercase tracking-[0.18em] text-white hover:bg-slate-800"
            type="submit"
          >
            {{ joining ? "Finding game..." : "Join Game" }}
          </button>
        </form>
      </div>

      <div class="rounded-[2rem] border border-slate-200/70 bg-white/80 p-6 shadow-pulse">
        <p class="text-sm font-medium uppercase tracking-[0.22em] text-slate-500">
          Hosting the game?
        </p>
        <h2 class="mt-2 font-display text-3xl text-ink">Lead every round from one screen</h2>
        <p class="mt-3 text-sm leading-7 text-slate-600">
          Create the room, display the join code, assign teams, control the
          music, reveal each answer, award points, and keep the live standings
          moving.
        </p>
        <div class="mt-5 flex flex-col gap-3 sm:flex-row">
          <NuxtLink
            to="/host/sign-in"
            class="rounded-2xl bg-ink px-5 py-3 text-center text-sm font-medium text-white hover:bg-slate-800"
          >
            Sign In as Host
          </NuxtLink>
          <a
            :href="`${config.public.backendOrigin}/admin/`"
            class="rounded-2xl border border-slate-300 bg-white px-5 py-3 text-center text-sm font-medium text-slate-700 hover:border-slate-400"
            rel="noreferrer"
            target="_blank"
          >
            Open Game Admin
          </a>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import type { PublicGame } from "~/types/game";

const config = useRuntimeConfig();
const { apiFetch, getErrorMessage } = useApi();
const joinIdentifier = ref("");
const joinError = ref("");
const joining = ref(false);
const uuidPattern = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

useSeoMeta({
  title: "Track Decode | Live Team Music Quiz",
  description: "Join a team, decode each track, score points for the song and artist, and climb the live leaderboard.",
});

async function goToJoinPage() {
  joinError.value = "";

  const identifier = joinIdentifier.value.trim();

  if (!identifier) {
    return;
  }

  if (uuidPattern.test(identifier)) {
    await navigateTo(`/join/${identifier}`);
    return;
  }

  joining.value = true;

  try {
    const game = await apiFetch<PublicGame>(
      `/games/join/code/${identifier.toUpperCase()}/`,
    );

    await navigateTo(`/join/${game.join_token}`);
  } catch (error) {
    joinError.value = getErrorMessage(
      error,
      "We couldn't find a game with that room code.",
    );
  } finally {
    joining.value = false;
  }
}
</script>
