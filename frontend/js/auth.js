/**
 * Shared authentication helpers + page guards for student pages.
 */

async function handleLogin(email, password) {
  const res = await Api.post("/auth/login", { email, password });
  if (res.data.user.role === "admin") {
    throw new Error("Please use the admin login page.");
  }
  setSession(res.data.token, res.data.user);
  return res.data.user;
}

async function handleRegister(name, email, password) {
  const res = await Api.post("/auth/register", { name, email, password });
  setSession(res.data.token, res.data.user);
  return res.data.user;
}

async function handleLogout() {
  try {
    await Api.post("/auth/logout");
  } catch (_e) {
    /* ignore network errors on logout */
  }
  clearSession();
  window.location.href = "login.html";
}

/** Guard for student-only pages. Redirects to login.html if not authenticated. */
function requireAuth() {
  const token = getToken();
  const user = getCurrentUser();
  if (!token || !user) {
    window.location.href = "login.html";
    return null;
  }
  if (user.role === "admin") {
    window.location.href = "admin-dashboard.html";
    return null;
  }
  return user;
}

function initTopbarUser(elementId) {
  const user = getCurrentUser();
  const el = document.getElementById(elementId);
  if (el && user) {
    el.textContent = `${user.name}`;
  }
}
