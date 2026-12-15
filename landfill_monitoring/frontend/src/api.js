// Talks to the real Django backend by default.
// For a browser-only demo (no backend), create frontend/.env with:  VITE_USE_MOCK=true
const USE_MOCK = import.meta.env.VITE_USE_MOCK === "true";
const STORE_KEY = "mock_operator_profiles";

// Where the Django login page lives (Registration app)
const BACKEND_URL = import.meta.env.VITE_BACKEND_URL ?? "";
export const LOGIN_URL = `${BACKEND_URL}/login/`;

// Django puts a CSRF token in a cookie; POST requests must send it back in a header
function csrfToken() {
  const m = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
  return m ? decodeURIComponent(m[1]) : "";
}

async function request(path, options = {}) {
  const method = (options.method || "GET").toUpperCase();
  const headers = { "Content-Type": "application/json" };
  if (method !== "GET") headers["X-CSRFToken"] = csrfToken();

  let res;
  try {
    res = await fetch(`/api${path}`, { credentials: "same-origin", ...options, headers });
  } catch {
    const err = new Error("Cannot reach the server. Check that the backend is running.");
    err.code = "NETWORK";
    throw err;
  }
  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    const d = body.detail || {};
    const err = new Error(d.message || "Something went wrong. Please try again.");
    err.code = d.code || "ERROR";
    if (res.status === 401 && !options.noRedirect) window.location.href = LOGIN_URL;
    throw err;
  }
  return body;
}

// ---------- mock (browser only, for demo) ----------
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const readStore = () => {
  try { return JSON.parse(localStorage.getItem(STORE_KEY)) || []; } catch { return []; }
};
// Starts at 3 so the first ID matches the design (SLF-2026-003)
const mockNextId = () => Math.max(2, ...readStore().map((p) => p.operator_id)) + 1;

// ---------- public functions ----------
export async function getNextOperatorId() {
  if (USE_MOCK) return mockNextId();
  try {
    const r = await request("/operator-profile/next-id");
    return r.operator_id;
  } catch {
    return null; // the form then shows "Assigned on save"
  }
}

export async function createOperatorProfile(payload) {
  if (USE_MOCK) {
    await wait(700);
    const list = readStore();
    if (list.some((p) => p.email_add === payload.email_add)) {
      const err = new Error("This email is already registered to another operator.");
      err.code = "EMAIL_EXISTS";
      throw err;
    }
    const record = { ...payload, operator_id: mockNextId(), created_at: new Date().toISOString() };
    try { localStorage.setItem(STORE_KEY, JSON.stringify([...list, record])); } catch { /* ignore */ }
    return { operator_id: record.operator_id, date_of_registration: record.created_at.slice(0, 10) };
  }
  return request("/operator-profile", { method: "POST", body: JSON.stringify(payload) });
}

// Returns { email } when logged in, or null when not (does not redirect)
export async function getCurrentUser() {
  if (USE_MOCK) return { email: "demo@example.com" };
  try {
    return await request("/auth/me", { noRedirect: true });
  } catch (err) {
    if (err.code === "AUTH_REQUIRED") return null;
    throw err;
  }
}

export async function logout() {
  if (USE_MOCK) { window.location.reload(); return; }
  try { await request("/auth/logout", { method: "POST", noRedirect: true }); } catch { /* ignore */ }
  window.location.href = LOGIN_URL;
}

// ---------- hauler profiles ----------
const HAULER_STORE_KEY = "mock_hauler_profiles";
const readHaulers = () => {
  try { return JSON.parse(localStorage.getItem(HAULER_STORE_KEY)) || []; } catch { return []; }
};
const mockNextHaulerId = () => Math.max(2, ...readHaulers().map((p) => p.operator_id)) + 1;

export async function getNextHaulerId() {
  if (USE_MOCK) return mockNextHaulerId();
  try {
    const r = await request("/hauler-profile/next-id");
    return r.operator_id;
  } catch {
    return null; // the form then shows "Assigned on save"
  }
}

export async function createHaulerProfile(payload) {
  if (USE_MOCK) {
    await wait(700);
    const list = readHaulers();
    if (list.some((p) => p.email_add === payload.email_add)) {
      const err = new Error("This email is already registered to another hauler.");
      err.code = "EMAIL_EXISTS";
      throw err;
    }
    const record = { ...payload, operator_id: mockNextHaulerId() };
    try { localStorage.setItem(HAULER_STORE_KEY, JSON.stringify([...list, record])); } catch { /* ignore */ }
    return { operator_id: record.operator_id, date_of_registration: new Date().toISOString().slice(0, 10) };
  }
  return request("/hauler-profile", { method: "POST", body: JSON.stringify(payload) });
}
// ---------- hauler vehicles ----------
export async function getNextVehicleId() {
  try {
    const r = await request("/hauler-vehicle/next-id");
    return r.vehicle_id;
  } catch {
    return null; // the form then shows "Assigned on save"
  }
}

export async function getMyHaulers() {
  const r = await request("/hauler-vehicle/haulers");
  return r.haulers; // [{ operator_id, name_of_operator }]
}

export async function createHaulerVehicle(payload) {
  return request("/hauler-vehicle", { method: "POST", body: JSON.stringify(payload) });
}

export async function listVehicles() {
  return request("/hauler-vehicle/list"); // { vehicles: [...], total }
}