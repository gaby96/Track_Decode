export default defineNuxtRouteMiddleware(async (to) => {
  const { checkSession } = useHostAuth();

  try {
    const session = await checkSession();

    if (!session.authenticated) {
      return navigateTo({
        path: "/host/sign-in",
        query: { redirect: to.fullPath },
      });
    }
  } catch {
    return navigateTo({
      path: "/host/sign-in",
      query: { redirect: to.fullPath },
    });
  }
});
