interface HostUser {
  username: string;
}

interface HostSessionResponse {
  authenticated: boolean;
  user: HostUser | null;
  csrfToken?: string;
}

export function useHostAuth() {
  const { apiFetch } = useApi();
  const { getCsrfToken, setCsrfToken } = useCsrfToken();
  const user = useState<HostUser | null>("host-user", () => null);
  const sessionChecked = useState<boolean>("host-session-checked", () => false);

  async function checkSession() {
    const response = await apiFetch<HostSessionResponse>("/auth/session/");
    user.value = response.authenticated ? response.user : null;
    sessionChecked.value = true;
    return response;
  }

  async function signIn(username: string, password: string) {
    const response = await apiFetch<HostSessionResponse>("/auth/login/", {
      method: "POST",
      headers: {
        "X-CSRFToken": await getCsrfToken(true),
      },
      body: { username, password },
    });

    user.value = response.user;
    sessionChecked.value = true;
    if (response.csrfToken) {
      setCsrfToken(response.csrfToken);
    }
    return response;
  }

  async function signOut() {
    const response = await apiFetch<HostSessionResponse>("/auth/logout/", {
      method: "POST",
      headers: {
        "X-CSRFToken": await getCsrfToken(true),
      },
    });

    user.value = null;
    sessionChecked.value = true;
    if (response.csrfToken) {
      setCsrfToken(response.csrfToken);
    }
  }

  return {
    user,
    sessionChecked,
    checkSession,
    signIn,
    signOut,
  };
}
