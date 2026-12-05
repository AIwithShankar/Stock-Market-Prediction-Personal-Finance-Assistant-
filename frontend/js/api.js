/**
 * Reusable fetch wrapper. Attaches the JWT automatically and normalizes
 * error handling (401 / 403 / 404 / 422 / 500) across the whole frontend.
 */
const API_BASE = "/api";

function getToken() {
  return localStorage.getItem("sbi_token");
}

function setSession(token, user) {
  localStorage.setItem("sbi_token", token);
  localStorage.setItem("sbi_user", JSON.stringify(user));
}

function getCurrentUser() {
  const raw = localStorage.getItem("sbi_user");
  return raw ? JSON.parse(raw) : null;
}

function clearSession() {
  localStorage.removeItem("sbi_token");
  localStorage.removeItem("sbi_user");
}

function redirectToLogin() {
  const user = getCurrentUser();
  clearSession();
  if (user && user.role === "admin") {
    window.location.href = "admin-login.html";
  } else {
    window.location.href = "login.html";
  }
}

async function apiRequest(method, path, body) {
  const headers = { "Content-Type": "application/json" };
  const token = getToken();
  if (token) headers["Authorization"] = `Bearer ${token}`;

  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch (networkError) {
    if (window.Toast) window.Toast.show("Network error. Please check your connection.", "error");
    throw networkError;
  }

  let data = null;
  try {
    data = await response.json();
  } catch (_e) {
    data = null;
  }

  if (response.status === 401) {
    if (window.Toast) window.Toast.show("Your session has expired. Please log in again.", "error");
    redirectToLogin();
    throw new Error((data && data.message) || "Unauthorized");
  }

  if (response.status === 403) {
    if (window.Toast) window.Toast.show("You do not have permission to perform this action.", "error");
    throw new Error((data && data.message) || "Forbidden");
  }

  if (response.status === 404) {
    throw new Error((data && data.message) || "Not found");
  }

  if (response.status === 422) {
    throw new Error((data && data.message) || "Validation failed");
  }

  if (response.status >= 500) {
    if (window.Toast) window.Toast.show("Something went wrong on the server. Please try again.", "error");
    throw new Error((data && data.message) || "Server error");
  }

  if (!response.ok) {
    throw new Error((data && data.message) || `Request failed (${response.status})`);
  }

  return data;
}

const Api = {
  get: (path) => apiRequest("GET", path),
  post: (path, body) => apiRequest("POST", path, body ?? {}),
  put: (path, body) => apiRequest("PUT", path, body ?? {}),
  patch: (path, body) => apiRequest("PATCH", path, body ?? {}),
  delete: (path) => apiRequest("DELETE", path),
};
