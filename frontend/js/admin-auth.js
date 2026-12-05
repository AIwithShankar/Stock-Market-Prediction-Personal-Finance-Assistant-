/**
 * Admin authentication helpers + page guards for admin pages.
 */

async function handleAdminLogin(email, password) {
  const res = await Api.post("/auth/login", { email, password });
  if (res.data.user.role !== "admin") {
    throw new Error("This account does not have admin access.");
  }
  setSession(res.data.token, res.data.user);
  return res.data.user;
}

async function handleAdminLogout() {
  try {
    await Api.post("/auth/logout");
  } catch (_e) {
    /* ignore */
  }
  clearSession();
  window.location.href = "admin-login.html";
}

/** Guard for admin-only pages. Redirects to admin-login.html if not an active admin. */
function requireAdmin() {
  const token = getToken();
  const user = getCurrentUser();
  if (!token || !user || user.role !== "admin") {
    window.location.href = "admin-login.html";
    return null;
  }
  return user;
}
