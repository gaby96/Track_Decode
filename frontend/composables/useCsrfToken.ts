export function useCsrfToken() {
  const csrfToken = useState<string>(
    "csrf-token",
    () => "",
  );

  async function getCsrfToken(forceRefresh = false) {
    if (import.meta.server) {
      return "";
    }

    if (csrfToken.value && !forceRefresh) {
      return csrfToken.value;
    }

    const response = await $fetch<{ csrfToken: string }>(
      "/api/csrf/",
      {
        credentials: "include",
      },
    );

    csrfToken.value = response.csrfToken;
    return csrfToken.value;
  }

  return {
    getCsrfToken,
    setCsrfToken(value: string) {
      csrfToken.value = value;
    },
  };
}
