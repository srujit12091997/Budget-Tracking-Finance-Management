const state = {
  sessionId: null,
  selectedTransactionId: null,
  selectedTransaction: null,
  messages: [],
  lastAssistant: null,
  retrievalResults: [],
  hasActiveDataset: false,
};

const els = {
  userIdInput: document.getElementById("userIdInput"),
  refreshAllBtn: document.getElementById("refreshAllBtn"),
  newSessionBtn: document.getElementById("newSessionBtn"),
  chatMessages: document.getElementById("chatMessages"),
  chatForm: document.getElementById("chatForm"),
  chatInput: document.getElementById("chatInput"),
  ingestForm: document.getElementById("ingestForm"),
  csvFileInput: document.getElementById("csvFileInput"),
  ingestStatus: document.getElementById("ingestStatus"),
  filtersForm: document.getElementById("filtersForm"),
  startDateInput: document.getElementById("startDateInput"),
  endDateInput: document.getElementById("endDateInput"),
  merchantInput: document.getElementById("merchantInput"),
  categoryInput: document.getElementById("categoryInput"),
  minAmountInput: document.getElementById("minAmountInput"),
  maxAmountInput: document.getElementById("maxAmountInput"),
  transactionsMeta: document.getElementById("transactionsMeta"),
  transactionsBody: document.getElementById("transactionsBody"),
  analyticsSummary: document.getElementById("analyticsSummary"),
  evidencePanel: document.getElementById("evidencePanel"),
  drawer: document.getElementById("drawer"),
  drawerContent: document.getElementById("drawerContent"),
  closeDrawerBtn: document.getElementById("closeDrawerBtn"),
  explainTxBtn: document.getElementById("explainTxBtn"),
};

function getUserId() {
  const raw = String(els.userIdInput.value || "").trim();
  if (!raw) {
    return null;
  }
  const parsed = Number(raw);
  if (!Number.isFinite(parsed) || parsed < 1) {
    return null;
  }
  return Math.floor(parsed);
}

function getFilters() {
  return {
    start_date: els.startDateInput.value || null,
    end_date: els.endDateInput.value || null,
    merchant_name: els.merchantInput.value.trim() || null,
    category_name: els.categoryInput.value.trim() || null,
    min_amount: els.minAmountInput.value || null,
    max_amount: els.maxAmountInput.value || null,
  };
}

function setIngestStatus(text, isError = false) {
  els.ingestStatus.textContent = text;
  els.ingestStatus.className = isError ? "subtle error" : "subtle";
}

function resetDataViews(message = "Upload a CSV to load data.") {
  els.transactionsMeta.textContent = message;
  els.transactionsBody.innerHTML = '<tr><td colspan="6" class="subtle">No data loaded yet.</td></tr>';
  els.analyticsSummary.innerHTML = '<div class="card"><div class="subtle">Analytics will appear after CSV upload.</div></div>';
  closeDrawer();
}

function ensureDatasetLoaded() {
  if (state.hasActiveDataset) {
    return true;
  }
  resetDataViews("Upload a CSV first to start analyzing transactions.");
  setIngestStatus("Upload a CSV file to begin.");
  return false;
}

function escapeHtml(value) {
  const div = document.createElement("div");
  div.textContent = value;
  return div.innerHTML;
}

async function apiRequest(url, options = {}) {
  const response = await fetch(url, options);
  const contentType = response.headers.get("content-type") || "";
  const payload = contentType.includes("application/json") ? await response.json() : await response.text();

  if (!response.ok) {
    const detail = typeof payload === "string" ? payload : payload.detail;
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  return payload;
}

function toQuery(params) {
  const query = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== null && value !== undefined && value !== "") {
      query.set(key, String(value));
    }
  });
  return query.toString();
}

function formatAmount(amount, direction) {
  const sign = direction === "credit" ? "+" : "-";
  return `${sign}$${Number(amount).toFixed(2)}`;
}

function renderTransactions(rows, total) {
  els.transactionsBody.innerHTML = "";
  if (!rows.length) {
    els.transactionsBody.innerHTML = '<tr><td colspan="6" class="subtle">No transactions found for current filters.</td></tr>';
    return;
  }

  rows.forEach((tx) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${escapeHtml(String(tx.posted_at).slice(0, 10))}</td>
      <td>${escapeHtml(tx.merchant_name || `merchant#${tx.merchant_id ?? "n/a"}`)}</td>
      <td>${escapeHtml(tx.category_name || `category#${tx.category_id ?? "n/a"}`)}</td>
      <td class="amount ${tx.direction}">${escapeHtml(formatAmount(tx.amount, tx.direction))}</td>
      <td>${escapeHtml(tx.direction)}</td>
      <td>${escapeHtml(tx.description_raw || tx.description_clean || "")}</td>
    `;
    tr.addEventListener("click", () => openTransactionDrawer(tx.id));
    els.transactionsBody.appendChild(tr);
  });
  els.transactionsMeta.textContent = `Total: ${total} transactions`;
}

function renderAnalytics(summary, spend, recurring) {
  const cards = [];
  cards.push(`
    <div class="card">
      <strong>Period</strong>
      <div class="subtle">${escapeHtml(summary.period.start_date)} to ${escapeHtml(summary.period.end_date)}</div>
    </div>
  `);

  const maxSpend = Math.max(...spend.totals.map((row) => row.amount), 1);
  cards.push(`
    <div class="card">
      <strong>Category Breakdown</strong>
      ${spend.totals.slice(0, 6).map((row) => `
        <div class="subtle">${escapeHtml(row.category)} - $${row.amount.toFixed(2)}</div>
        <div class="bar" style="width:${Math.max(10, (row.amount / maxSpend) * 100)}%"></div>
      `).join("") || '<div class="subtle">No category totals yet.</div>'}
    </div>
  `);

  cards.push(`
    <div class="card">
      <strong>Top Merchants</strong>
      ${summary.top_merchants.map((row) => `
        <div>${escapeHtml(row.merchant_name)}: <span class="subtle">$${row.total_amount.toFixed(2)} (${row.tx_count} tx)</span></div>
      `).join("") || '<div class="subtle">No merchant activity yet.</div>'}
    </div>
  `);

  cards.push(`
    <div class="card">
      <strong>Anomaly Hints</strong>
      ${summary.anomalies.map((row) => `
        <div>
          tx:${row.transaction_id} ${escapeHtml(row.date)} ${escapeHtml(row.merchant_name)} $${row.amount.toFixed(2)}
          <div class="subtle">${escapeHtml(row.reason)}</div>
        </div>
      `).join("") || '<div class="subtle">No anomaly hints in this window.</div>'}
    </div>
  `);

  cards.push(`
    <div class="card">
      <strong>Recurring Charges</strong>
      ${recurring.recurring.map((row) => `
        <div>${escapeHtml(row.merchant)}: <span class="subtle">$${row.avg_amount.toFixed(2)} next ${escapeHtml(row.next_estimate)}</span></div>
      `).join("") || '<div class="subtle">No recurring charges detected.</div>'}
    </div>
  `);

  els.analyticsSummary.innerHTML = cards.join("");
}

function renderChat() {
  els.chatMessages.innerHTML = "";
  if (!state.messages.length) {
    els.chatMessages.innerHTML = '<div class="subtle">Start by asking a question like "Where did I overspend last month?"</div>';
    return;
  }

  state.messages.forEach((msg) => {
    const messageDiv = document.createElement("div");
    messageDiv.className = `message ${msg.role}`;

    const time = msg.created_at ? String(msg.created_at).replace("T", " ").slice(0, 19) : "now";
    const roleLabel = msg.role === "assistant" ? "Copilot" : "You";
    const content = escapeHtml(msg.content || "");
    messageDiv.innerHTML = `
      <div class="meta">
        <span>${roleLabel}</span>
        <span>${escapeHtml(time)}</span>
      </div>
      <pre>${content}</pre>
    `;

    if (msg.role === "assistant") {
      const evidenceBtn = document.createElement("button");
      evidenceBtn.className = "btn secondary evidence-actions";
      evidenceBtn.textContent = "Why did you say that?";
      evidenceBtn.addEventListener("click", () => loadEvidenceForMessage(msg));
      messageDiv.appendChild(evidenceBtn);
    }
    els.chatMessages.appendChild(messageDiv);
  });
  els.chatMessages.scrollTop = els.chatMessages.scrollHeight;
}

function renderEvidence() {
  if (!state.lastAssistant) {
    els.evidencePanel.innerHTML = '<div class="subtle">Evidence appears here after a copilot response.</div>';
    return;
  }

  const citations = state.lastAssistant.citations || [];
  const toolTrace = state.lastAssistant.tool_trace || [];
  const chunks = state.retrievalResults || [];

  const citationHtml = citations.length
    ? citations.map((id) => `<span class="pill">tx:${id}</span>`).join("")
    : '<div class="subtle">No citations returned.</div>';
  const toolHtml = toolTrace.length
    ? toolTrace.map((row) => `<div class="subtle">${escapeHtml(row.tool)} ${escapeHtml(JSON.stringify(row.args || {}))}</div>`).join("")
    : '<div class="subtle">No tool trace returned.</div>';
  const chunkHtml = chunks.length
    ? chunks.slice(0, 5).map((row) => `
      <div class="card">
        <div><strong>#${row.rank}</strong> ${escapeHtml(row.source_type)} score=${row.score.toFixed(4)}</div>
        <div class="subtle">${escapeHtml(row.chunk_text.slice(0, 260))}${row.chunk_text.length > 260 ? "..." : ""}</div>
        <div>${(row.transaction_ids || []).map((id) => `<span class="pill">tx:${id}</span>`).join("")}</div>
      </div>
    `).join("")
    : '<div class="subtle">Click "Why did you say that?" to fetch retrieval chunks.</div>';

  els.evidencePanel.innerHTML = `
    <div class="card">
      <strong>Answer</strong>
      <div class="subtle">${escapeHtml(state.lastAssistant.content || "")}</div>
    </div>
    <div class="card">
      <strong>Citations</strong>
      <div>${citationHtml}</div>
    </div>
    <div class="card">
      <strong>Tool Trace</strong>
      ${toolHtml}
    </div>
    ${chunkHtml}
  `;
}

async function ensureChatSession() {
  const userId = getUserId();
  if (!userId) {
    throw new Error("Set a valid user ID or upload a CSV to auto-create one.");
  }
  if (state.sessionId) {
    return state.sessionId;
  }
  const payload = await apiRequest("/v1/chat/sessions", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ user_id: userId, title: "Finance Copilot Session" }),
  });
  state.sessionId = payload.session_id;
  return state.sessionId;
}

async function sendChatMessage(message) {
  if (!ensureDatasetLoaded()) {
    return;
  }
  const trimmed = message.trim();
  if (!trimmed) {
    return;
  }
  await ensureChatSession();

  state.messages.push({ role: "user", content: trimmed, created_at: new Date().toISOString() });
  renderChat();
  els.chatInput.value = "";

  const placeholder = { role: "assistant", content: "Thinking...", created_at: new Date().toISOString() };
  state.messages.push(placeholder);
  renderChat();

  try {
    const payload = await apiRequest(`/v1/chat/sessions/${state.sessionId}/messages`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ user_id: getUserId(), message: trimmed }),
    });
    placeholder.content = payload.answer;
    placeholder.citations = payload.citations;
    placeholder.tool_trace = payload.tool_trace;
    placeholder.source_query = trimmed;
    state.lastAssistant = placeholder;
    state.retrievalResults = [];
  } catch (error) {
    placeholder.content = `Failed to get answer: ${error.message}`;
    placeholder.citations = [];
    placeholder.tool_trace = [];
  }
  renderChat();
  renderEvidence();
}

async function loadEvidenceForMessage(msg) {
  if (!ensureDatasetLoaded()) {
    return;
  }
  if (!msg.source_query) {
    return;
  }
  try {
    const filters = getFilters();
    const payload = {
      user_id: getUserId(),
      query: msg.source_query,
      top_k: 30,
      rerank_k: 8,
      start_date: filters.start_date,
      end_date: filters.end_date,
      merchant_id: state.selectedTransaction?.merchant_id || null,
      category_id: state.selectedTransaction?.category_id || null,
    };
    const response = await apiRequest("/v1/retrieval/debug", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    state.lastAssistant = msg;
    state.retrievalResults = response.results || [];
    renderEvidence();
  } catch (error) {
    state.lastAssistant = msg;
    state.retrievalResults = [];
    els.evidencePanel.innerHTML = `<div class="error">Could not load evidence: ${escapeHtml(error.message)}</div>`;
  }
}

async function loadTransactions() {
  if (!ensureDatasetLoaded()) {
    return;
  }
  const userId = getUserId();
  if (!userId) {
    throw new Error("User ID is required.");
  }
  const filters = getFilters();
  const query = toQuery({
    user_id: userId,
    ...filters,
    page: 1,
    page_size: 100,
  });
  const payload = await apiRequest(`/v1/transactions?${query}`);
  renderTransactions(payload.items || [], payload.total || 0);
}

async function loadAnalytics() {
  if (!ensureDatasetLoaded()) {
    return;
  }
  const userId = getUserId();
  if (!userId) {
    throw new Error("User ID is required.");
  }
  const filters = getFilters();
  const query = toQuery({
    user_id: userId,
    start_date: filters.start_date,
    end_date: filters.end_date,
    top_merchants_limit: 5,
  });
  const [summary, spend, recurring] = await Promise.all([
    apiRequest(`/v1/insights/summary?${query}`),
    apiRequest(`/v1/insights/spend-by-category?${toQuery({ user_id: userId, start_date: filters.start_date, end_date: filters.end_date })}`),
    apiRequest(`/v1/insights/recurring?${toQuery({ user_id: userId })}`),
  ]);
  renderAnalytics(summary, spend, recurring);
}

function renderDrawer(tx) {
  if (!tx) {
    els.drawerContent.innerHTML = '<div class="subtle">Select a transaction to view details.</div>';
    return;
  }
  els.drawerContent.innerHTML = `
    <div class="kv"><strong>ID</strong><span>${tx.id}</span></div>
    <div class="kv"><strong>Date</strong><span>${escapeHtml(String(tx.posted_at).slice(0, 10))}</span></div>
    <div class="kv"><strong>Merchant</strong><span>${escapeHtml(tx.merchant_name || `merchant#${tx.merchant_id ?? "n/a"}`)}</span></div>
    <div class="kv"><strong>Category</strong><span>${escapeHtml(tx.category_name || `category#${tx.category_id ?? "n/a"}`)}</span></div>
    <div class="kv"><strong>Amount</strong><span>${escapeHtml(formatAmount(tx.amount, tx.direction))}</span></div>
    <div class="kv"><strong>Direction</strong><span>${escapeHtml(tx.direction)}</span></div>
    <div class="kv"><strong>Recurring</strong><span>${tx.is_recurring ? "Yes" : "No"}</span></div>
    <div class="kv"><strong>Description</strong><span>${escapeHtml(tx.description_raw || "")}</span></div>
  `;
}

async function openTransactionDrawer(transactionId) {
  if (!ensureDatasetLoaded()) {
    return;
  }
  const userId = getUserId();
  if (!userId) {
    return;
  }
  state.selectedTransactionId = transactionId;
  els.drawer.classList.remove("hidden");
  els.drawerContent.innerHTML = '<div class="subtle">Loading transaction detail...</div>';
  try {
    const tx = await apiRequest(`/v1/transactions/${transactionId}?${toQuery({ user_id: userId })}`);
    state.selectedTransaction = tx;
    renderDrawer(tx);
  } catch (error) {
    els.drawerContent.innerHTML = `<div class="error">Could not load transaction: ${escapeHtml(error.message)}</div>`;
  }
}

function closeDrawer() {
  els.drawer.classList.add("hidden");
}

async function handleIngest(event) {
  event.preventDefault();
  const file = els.csvFileInput.files?.[0];
  if (!file) {
    setIngestStatus("Select a CSV first.", true);
    return;
  }
  let userId = getUserId();
  if (!userId) {
    userId = Math.floor(Date.now() / 1000);
    els.userIdInput.value = String(userId);
  }

  try {
    setIngestStatus("Uploading...");
    const formData = new FormData();
    formData.append("user_id", String(userId));
    formData.append("file", file);

    const job = await apiRequest("/v1/ingest/csv", {
      method: "POST",
      body: formData,
    });

    setIngestStatus(`Job ${job.job_id} queued...`);
    for (let attempt = 0; attempt < 30; attempt += 1) {
      // Poll background ingest job for status updates.
      await new Promise((resolve) => setTimeout(resolve, 1000));
      const status = await apiRequest(`/v1/ingest/jobs/${job.job_id}`);
      setIngestStatus(`Status: ${status.status} | rows: ${status.rows_processed}`);
      if (status.status.startsWith("completed") || status.status === "failed") {
        break;
      }
    }
    state.hasActiveDataset = true;
    await refreshAll();
  } catch (error) {
    setIngestStatus(`Upload failed: ${error.message}`, true);
  }
}

async function refreshAll() {
  if (!ensureDatasetLoaded()) {
    return;
  }
  try {
    await Promise.all([loadTransactions(), loadAnalytics()]);
  } catch (error) {
    els.transactionsMeta.innerHTML = `<span class="error">Load failed: ${escapeHtml(error.message)}</span>`;
  }
}

function startNewChatSession() {
  state.sessionId = null;
  state.messages = [];
  state.lastAssistant = null;
  state.retrievalResults = [];
  renderChat();
  renderEvidence();
}

function wireEvents() {
  els.refreshAllBtn.addEventListener("click", async () => {
    if (!ensureDatasetLoaded()) {
      return;
    }
    await refreshAll();
  });
  els.newSessionBtn.addEventListener("click", startNewChatSession);
  els.filtersForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!ensureDatasetLoaded()) {
      return;
    }
    await refreshAll();
  });
  els.chatForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    await sendChatMessage(els.chatInput.value);
  });
  els.ingestForm.addEventListener("submit", handleIngest);
  els.closeDrawerBtn.addEventListener("click", closeDrawer);
  els.explainTxBtn.addEventListener("click", async () => {
    const tx = state.selectedTransaction;
    if (!tx) {
      return;
    }
    const date = String(tx.posted_at).slice(0, 10);
    const merchant = tx.merchant_name || `merchant ${tx.merchant_id ?? "unknown"}`;
    const prompt = `Explain transaction ${tx.id} on ${date} at ${merchant} for $${Number(tx.amount).toFixed(2)} and tell me if it might be unusual compared to similar past transactions.`;
    await sendChatMessage(prompt);
  });
  els.userIdInput.addEventListener("change", async () => {
    startNewChatSession();
    state.hasActiveDataset = false;
    state.selectedTransaction = null;
    state.selectedTransactionId = null;
    setIngestStatus("User changed. Upload a CSV to load data for this user.");
    closeDrawer();
    resetDataViews("Upload a CSV to load data for this user.");
  });
}

async function init() {
  wireEvents();
  renderChat();
  renderEvidence();
  resetDataViews();
}

init();
