<template>
  <div class="mx-auto grid max-w-5xl gap-6 py-6 lg:grid-cols-[1.05fr_0.95fr] lg:items-stretch lg:py-12">
    <section class="overflow-hidden rounded-[2rem] bg-ink p-7 text-white shadow-pulse sm:p-9">
      <p class="text-xs font-bold uppercase tracking-[0.24em] text-sky-200">
        Host access
      </p>
      <h1 class="mt-4 max-w-xl font-display text-4xl leading-tight sm:text-5xl">
        Run the room. Keep the controls private.
      </h1>
      <p class="mt-5 max-w-xl text-base leading-7 text-slate-300">
        Sign in with your Track Decode host account to create games, manage teams, control Spotify playback, and score each round.
      </p>

      <div class="mt-10 grid gap-3 text-sm text-slate-200 sm:grid-cols-3 lg:grid-cols-1 xl:grid-cols-3">
        <div class="rounded-2xl border border-white/10 bg-white/5 p-4">
          Private host controls
        </div>
        <div class="rounded-2xl border border-white/10 bg-white/5 p-4">
          Live room management
        </div>
        <div class="rounded-2xl border border-white/10 bg-white/5 p-4">
          Secure session sign-in
        </div>
      </div>
    </section>

    <section class="rounded-[2rem] border border-white/70 bg-[var(--card-strong)] p-6 shadow-pulse backdrop-blur sm:p-8">
      <p class="text-sm font-medium uppercase tracking-[0.22em] text-slate-500">
        Welcome back
      </p>
      <h2 class="mt-2 font-display text-3xl text-ink">Sign in as host</h2>
      <p class="mt-3 text-sm leading-6 text-slate-600">
        Use the same username and password as the Django admin account.
      </p>

      <form class="mt-7 space-y-5" @submit.prevent="submitSignIn">
        <label class="block space-y-2" for="host-username">
          <span class="text-sm font-medium text-slate-700">Username</span>
          <input
            id="host-username"
            v-model.trim="username"
            autocomplete="username"
            autofocus
            class="min-h-12 w-full rounded-2xl border border-slate-300 bg-white px-4 py-3 text-base text-ink outline-none placeholder:text-slate-400 focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
            name="username"
            placeholder="Enter your username"
            required
            type="text"
          >
        </label>

        <div class="space-y-2">
          <label class="block text-sm font-medium text-slate-700" for="host-password">
            Password
          </label>
          <div class="relative">
            <input
              id="host-password"
              v-model="password"
              autocomplete="current-password"
              class="min-h-12 w-full rounded-2xl border border-slate-300 bg-white py-3 pl-4 pr-20 text-base text-ink outline-none placeholder:text-slate-400 focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
              name="password"
              placeholder="Enter your password"
              required
              :type="showPassword ? 'text' : 'password'"
            >
            <button
              :aria-label="showPassword ? 'Hide password' : 'Show password'"
              class="absolute inset-y-0 right-1 my-auto min-h-11 cursor-pointer rounded-xl px-3 text-sm font-medium text-slate-600 hover:bg-slate-100 hover:text-ink focus:outline-none focus:ring-4 focus:ring-blue-100"
              type="button"
              @click="showPassword = !showPassword"
            >
              {{ showPassword ? "Hide" : "Show" }}
            </button>
          </div>
        </div>

        <div
          v-if="errorMessage"
          aria-live="polite"
          class="rounded-2xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700"
          role="alert"
        >
          {{ errorMessage }}
        </div>

        <button
          :disabled="submitting || !username || !password"
          class="min-h-12 w-full cursor-pointer rounded-2xl bg-ink px-5 py-3 text-sm font-bold uppercase tracking-[0.18em] text-white hover:bg-slate-800 focus:outline-none focus:ring-4 focus:ring-blue-200 disabled:cursor-not-allowed disabled:bg-slate-400"
          type="submit"
        >
          {{ submitting ? "Signing in..." : "Sign in to dashboard" }}
        </button>
      </form>

      <NuxtLink
        class="mt-5 block min-h-11 rounded-2xl px-4 py-3 text-center text-sm font-medium text-slate-600 hover:bg-slate-100 hover:text-ink focus:outline-none focus:ring-4 focus:ring-blue-100"
        to="/"
      >
        Back to player entry
      </NuxtLink>
    </section>
  </div>
</template>

<script setup lang="ts">
const route = useRoute();
const { getErrorMessage } = useApi();
const { checkSession, signIn } = useHostAuth();

const username = ref("");
const password = ref("");
const showPassword = ref(false);
const submitting = ref(false);
const errorMessage = ref("");

const redirectTarget = computed(() => {
  const requested = typeof route.query.redirect === "string"
    ? route.query.redirect
    : "/host";

  return requested.startsWith("/host") && !requested.startsWith("/host/sign-in")
    ? requested
    : "/host";
});

useSeoMeta({
  title: "Host Sign In",
  description: "Sign in to the Track Decode host dashboard.",
});

onMounted(async () => {
  try {
    const session = await checkSession();
    if (session.authenticated) {
      await navigateTo(redirectTarget.value, { replace: true });
    }
  } catch {
    // The form remains available when the initial session check fails.
  }
});

async function submitSignIn() {
  errorMessage.value = "";
  submitting.value = true;

  try {
    await signIn(username.value, password.value);
    password.value = "";
    await navigateTo(redirectTarget.value, { replace: true });
  } catch (error) {
    errorMessage.value = getErrorMessage(
      error,
      "Sign-in failed. Check your username and password and try again.",
    );
  } finally {
    submitting.value = false;
  }
}
</script>
