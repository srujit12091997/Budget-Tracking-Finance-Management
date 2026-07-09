const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/v1";
const TOKEN_KEY = "smartledger-token";

export function getStoredToken() {
  return localStorage.getItem(TOKEN_KEY) || "";
}

export function setStoredToken(token) {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

async function request(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  const token = getStoredToken();
  if (token) headers["Authorization"] = `Bearer ${token}`;
  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const payload = await res.json();
      if (typeof payload?.detail === "string") {
        message = payload.detail;
      } else if (Array.isArray(payload?.detail)) {
        message = payload.detail.map((item) => item.msg || JSON.stringify(item)).join(", ");
      } else if (typeof payload?.message === "string") {
        message = payload.message;
      }
    } catch {
      const errText = await res.text();
      if (errText) message = errText;
    }
    throw new Error(message);
  }
  return res.json();
}

function buildQuery(params = {}) {
  const query = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    // Identity is carried by the bearer token, never by a client-supplied user_id.
    if (key === "user_id" || value === undefined || value === null || value === "") return;
    query.set(key, String(value));
  });
  const text = query.toString();
  return text ? `?${text}` : "";
}

export const api = {
  health: () => request("/health"),
  authToken: async (email) => {
    const data = await request("/auth/token", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email }),
    });
    setStoredToken(data.token);
    return data;
  },
  me: () => request("/auth/me"),
  uploadFile: (file) => {
    const form = new FormData();
    form.append("file", file);
    return request("/ingest/upload", { method: "POST", body: form });
  },
  uploadJob: (jobId) => request(`/ingest/jobs/${jobId}`),
  loadSampleData: () =>
    request("/ingest/sample", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({}),
    }),
  dashboardOverview: (params) => request(`/insights/dashboard${buildQuery(params)}`),
  monthlySummary: (params) => request(`/insights/monthly-summary${buildQuery(params)}`),
  monthlyBalanceSeries: (params) => request(`/insights/monthly-balance-series${buildQuery(params)}`),
  categoryTotals: (params) => request(`/insights/category-totals${buildQuery(params)}`),
  incomeVsExpense: (params) => request(`/insights/income-vs-expense${buildQuery(params)}`),
  dailyTrend: (params) => request(`/insights/daily-trend${buildQuery(params)}`),
  listCategories: (params) => request(`/categories${buildQuery(params)}`),
  listTransactions: (params) => request(`/transactions${buildQuery(params)}`),
  getTransaction: (id, params) => request(`/transactions/${id}${buildQuery(params)}`),
  patchTransaction: (id, payload) =>
    request(`/transactions/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  createSession: (payload) => request("/chat/sessions", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  }),
  sendMessage: (sessionId, payload) => request(`/chat/sessions/${sessionId}/messages`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  }),
  getMessages: (sessionId) => request(`/chat/sessions/${sessionId}/messages`),
  retrievalDebug: (payload) => request("/retrieval/debug", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  }),
};
