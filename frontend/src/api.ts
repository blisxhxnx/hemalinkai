const BASE = (import.meta as any).env?.VITE_API_BASE || "/api";

export function getToken() { return localStorage.getItem("hl_token") || ""; }
export function setToken(t: string) { localStorage.setItem("hl_token", t); }
export function getRole() { return localStorage.getItem("hl_role") || ""; }
export function clearAuth() { localStorage.removeItem("hl_token"); localStorage.removeItem("hl_role"); }

async function req(path: string, opts: RequestInit = {}) {
  const res = await fetch(BASE + path, {
    ...opts,
    headers: {
      "Content-Type": "application/json",
      ...(getToken() ? { Authorization: "Bearer " + getToken() } : {}),
      ...(opts.headers || {}),
    },
  });
  if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || res.statusText);
  return res.json();
}

export const api = {
  health: () => req("/health"),
  login: (username: string, password: string) =>
    req("/auth/login", { method: "POST", body: JSON.stringify({ username, password }) }),
  patients: (limit = 50) => req(`/patients?limit=${limit}`),
  patient: (id: string) => req(`/patients/${id}`),
  forecast: (id: string) => req(`/patients/${id}/forecast`),
  donors: (limit = 50) => req(`/donors?limit=${limit}`),
  createRequest: (patient_id: string) =>
    req("/requests", { method: "POST", body: JSON.stringify({ patient_id }) }),
  recommendations: (rid: string, k = 10) => req(`/requests/${rid}/recommendations?top_k=${k}`),
  matchingAnalytics: () => req("/analytics/matching"),
  experiments: () => req("/analytics/experiments"),
  draft: (donor_id: string, request_id: string) =>
    req("/communication/draft", { method: "POST", body: JSON.stringify({ donor_id, request_id }) }),
};
