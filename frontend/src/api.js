const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/v1";

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, options);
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
    if (value === undefined || value === null || value === "") return;
    query.set(key, String(value));
  });
  const text = query.toString();
  return text ? `?${text}` : "";
}

export const api = {
  health: () => request("/health"),
  uploadFile: (file, userId) => {
    const form = new FormData();
    form.append("file", file);
    form.append("user_id", String(userId));
    return request("/ingest/upload", { method: "POST", body: form });
  },
  uploadJob: (jobId) => request(`/ingest/jobs/${jobId}`),
  dashboardOverview: (params) => request(`/insights/dashboard${buildQuery(params)}`),
  monthlySummary: (params) => request(`/insights/monthly-summary${buildQuery(params)}`),
  monthlyBalanceSeries: (params) => request(`/insights/monthly-balance-series${buildQuery(params)}`),
  categoryTotals: (params) => request(`/insights/category-totals${buildQuery(params)}`),
  incomeVsExpense: (params) => request(`/insights/income-vs-expense${buildQuery(params)}`),
  dailyTrend: (params) => request(`/insights/daily-trend${buildQuery(params)}`),
  listCategories: (params) => request(`/categories${buildQuery(params)}`),
  listTransactions: (params) => request(`/transactions${buildQuery(params)}`),
  getTransaction: (id, params) => request(`/transactions/${id}${buildQuery(params)}`),
  patchTransaction: (id, userId, payload) =>
    request(`/transactions/${id}${buildQuery({ user_id: userId })}`, {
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
  getMessages: (sessionId, userId) => request(`/chat/sessions/${sessionId}/messages?user_id=${userId}`),
  retrievalDebug: (payload) => request("/retrieval/debug", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  }),
};
