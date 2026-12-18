let cachedCsrfToken = null;

async function ensureCsrfToken() {
  if (cachedCsrfToken) return cachedCsrfToken;
  const resp = await fetch("/api/auth/csrf", { credentials: "same-origin" });
  const json = await resp.json();
  if (json.success && json.data && json.data.csrf_token) {
    cachedCsrfToken = json.data.csrf_token;
  }
  return cachedCsrfToken;
}

async function apiRequest(path, options = {}) {
  const method = (options.method || "GET").toUpperCase();
  const headers = { ...(options.headers || {}) };

  if (["POST", "PUT", "PATCH", "DELETE"].includes(method)) {
    const token = await ensureCsrfToken();
    if (token) headers["X-CSRFToken"] = token;
    if (options.body && !(options.body instanceof FormData) && !headers["Content-Type"]) {
      headers["Content-Type"] = "application/json";
    }
  }

  const resp = await fetch(path, {
    ...options,
    method,
    headers,
    credentials: "same-origin",
  });

  const payload = await resp.json().catch(() => ({
    success: false,
    message: "Unexpected server response.",
    error: { code: "invalid_json" },
  }));

  if (!resp.ok || !payload.success) {
    const err = new Error(payload.message || "Request failed");
    err.status = resp.status;
    err.code = payload.error ? payload.error.code : "error";
    throw err;
  }

  if (payload.data && payload.data.csrf_token) {
    cachedCsrfToken = payload.data.csrf_token;
  }

  return payload;
}

function dashboardPathForRole(role) {
  if (role === "doctor") return "/doctor-dashboard.html";
  if (role === "admin") return "/admin-dashboard.html";
  return "/patient-dashboard.html";
}

async function requireRoleSession(expectedRole) {
  try {
    const res = await apiRequest("/api/users/me");
    const user = res.data.user;
    if (expectedRole && user.role !== expectedRole) {
      window.location.href = dashboardPathForRole(user.role);
      return null;
    }
    return user;
  } catch (_err) {
    window.location.href = "/login.html";
    return null;
  }
}

async function handleLogout() {
  try {
    await apiRequest("/api/auth/logout", { method: "POST" });
  } finally {
    cachedCsrfToken = null;
    window.location.href = "/login.html";
  }
}
