import { useEffect, useMemo, useState } from "react";
import { api } from "../api";
import ChartRenderer from "../components/charts/ChartRenderer";
import Badge from "../components/ui/Badge";
import Button from "../components/ui/Button";
import Card from "../components/ui/Card";
import EmptyState from "../components/ui/EmptyState";
import PageHeader from "../components/ui/PageHeader";
import { useToast } from "../components/ui/ToastProvider";
import { formatCurrency } from "../lib/format";

const SUGGESTED_PROMPTS = [
  "How much did I spend on food last month?",
  "Which month had the highest expenses?",
  "Show my spending breakdown for January",
  "Why was March expensive?",
  "What is my opening and closing balance this month?",
];

function wait(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function buildContext(activeTransaction, startDate, endDate) {
  return {
    start_date: startDate,
    end_date: endDate,
    category: activeTransaction?.category_name || activeTransaction?.category || null,
    merchant: activeTransaction?.merchant || null,
  };
}

export default function CopilotPage({ userId, startDate, endDate, activeTransaction }) {
  const { pushToast } = useToast();
  const [sessionId, setSessionId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState(SUGGESTED_PROMPTS[0]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [focusedAssistantMessageId, setFocusedAssistantMessageId] = useState(null);

  useEffect(() => {
    let mounted = true;
    async function init() {
      setError("");
      try {
        const created = await api.createSession({ user_id: userId, title: "Expense Intelligence Copilot" });
        if (!mounted) return;
        setSessionId(created.session_id);
        setMessages([]);
      } catch (err) {
        if (mounted) setError(err.message);
      }
    }
    init();
    return () => {
      mounted = false;
    };
  }, [userId]);

  async function streamAssistantMessage(messageId, finalText) {
    let cursor = 0;
    const step = 8;
    while (cursor < finalText.length) {
      cursor = Math.min(cursor + step, finalText.length);
      const nextText = finalText.slice(0, cursor);
      setMessages((prev) =>
        prev.map((msg) => (msg.id === messageId ? { ...msg, answer: nextText, isStreaming: cursor < finalText.length } : msg))
      );
      await wait(18);
    }
  }

  async function sendMessage() {
    if (!sessionId || !input.trim() || busy) return;
    const prompt = input.trim();
    const userMessageId = `u-${Date.now()}`;
    const assistantMessageId = `a-${Date.now()}`;
    const context = buildContext(activeTransaction, startDate, endDate);

    setBusy(true);
    setError("");
    setInput("");
    setMessages((prev) => [
      ...prev,
      { id: userMessageId, role: "user", content: prompt },
      { id: assistantMessageId, role: "assistant", answer: "", isStreaming: true, metrics: {}, citations: [], evidence: [], retrieval: [] },
    ]);

    try {
      const [answer, retrieval] = await Promise.all([
        api.sendMessage(sessionId, { user_id: userId, message: prompt, ...context }),
        api
          .retrievalDebug({
            user_id: userId,
            query: prompt,
            top_k: 12,
            rerank_k: 6,
            start_date: startDate,
            end_date: endDate,
            merchant: context.merchant,
            category: context.category,
          })
          .catch(() => ({ results: [] })),
      ]);

      setMessages((prev) =>
        prev.map((msg) =>
          msg.id === assistantMessageId
            ? {
                ...msg,
                answer: "",
                fullAnswer: answer.answer || "",
                metrics: answer.metrics || {},
                citations: answer.citations || [],
                evidence: answer.evidence || [],
                chart: answer.chart || null,
                retrieval: retrieval?.results || [],
              }
            : msg
        )
      );
      await streamAssistantMessage(assistantMessageId, answer.answer || "");
      setFocusedAssistantMessageId(assistantMessageId);
    } catch (err) {
      setError(err.message);
      setMessages((prev) =>
        prev.map((msg) => (msg.id === assistantMessageId ? { ...msg, isStreaming: false, answer: "Request failed." } : msg))
      );
    } finally {
      setBusy(false);
    }
  }

  const assistantMessages = useMemo(() => messages.filter((msg) => msg.role === "assistant"), [messages]);
  const focusedMessage =
    assistantMessages.find((msg) => msg.id === focusedAssistantMessageId) ||
    assistantMessages[assistantMessages.length - 1] ||
    null;

  return (
    <div className="page-stack">
      <PageHeader
        title="SmartLedger"
        subtitle="Ask natural-language questions and review evidence-backed transaction reasoning."
        actions={
          <Badge tone={activeTransaction ? "info" : "neutral"}>
            Focus:{" "}
            {activeTransaction
              ? `${activeTransaction.txn_date || activeTransaction.date} | ${activeTransaction.merchant || "Unknown"}`
              : "None"}
          </Badge>
        }
      />

      <div className="copilot-layout">
        <Card
          title="Conversation"
          subtitle="Grounded responses based on your uploaded transactions"
          className="copilot-chat-card"
          actions={
            <Button variant="secondary" size="sm" onClick={() => setInput(SUGGESTED_PROMPTS[Math.floor(Math.random() * SUGGESTED_PROMPTS.length)])}>
              Suggest Prompt
            </Button>
          }
        >
          <div className="suggestion-row">
            {SUGGESTED_PROMPTS.map((prompt) => (
              <button key={prompt} type="button" className="suggestion-pill" onClick={() => setInput(prompt)}>
                {prompt}
              </button>
            ))}
          </div>

          <div className="chat-log">
            {!messages.length ? (
              <EmptyState title="Ask your first question" description="Examples: Which month had the highest expense?" />
            ) : (
              messages.map((message) => (
                <div
                  className={`chat-message ${message.role} ${focusedAssistantMessageId === message.id ? "is-focused" : ""}`}
                  key={message.id}
                  onClick={() => {
                    if (message.role === "assistant") setFocusedAssistantMessageId(message.id);
                  }}
                >
                  <div className="chat-message-header">
                    <p className="chat-role">{message.role === "user" ? "You" : "SmartLedger"}</p>
                    {message.role === "assistant" ? (
                      <div className="chat-message-actions">
                        <button
                          type="button"
                          className="link-button"
                          onClick={(event) => {
                            event.stopPropagation();
                            navigator.clipboard.writeText(message.answer || "");
                            pushToast({ title: "Copied response", variant: "success" });
                          }}
                        >
                          Copy
                        </button>
                      </div>
                    ) : null}
                  </div>

                  <p className="chat-text">{message.content || message.answer || ""}</p>
                  {message.isStreaming ? <p className="typing-indicator">Streaming response...</p> : null}

                  {message.role === "assistant" && message.metrics && Object.keys(message.metrics).length ? (
                    <div className="metrics-inline">
                      {Object.entries(message.metrics).map(([key, value]) => (
                        <div className="metric-inline" key={`${message.id}-${key}`}>
                          <span>{key}</span>
                          <strong>{String(value)}</strong>
                        </div>
                      ))}
                    </div>
                  ) : null}

                  {message.role === "assistant" && message.chart ? <ChartRenderer chart={message.chart} /> : null}
                </div>
              ))
            )}
          </div>

          <div className="chat-input-row">
            <textarea
              value={input}
              onChange={(event) => setInput(event.target.value)}
              placeholder="How much did I spend on food last month?"
            />
            <Button onClick={sendMessage} loading={busy}>
              {busy ? "Analyzing..." : "Ask SmartLedger"}
            </Button>
          </div>
          {error ? <p className="error-text">{error}</p> : null}
        </Card>

        <Card title="Evidence Panel" subtitle="Transactions and retrieval sources used for the current answer">
          {!focusedMessage ? (
            <EmptyState title="No evidence yet" description="Send a question to see grounding details." />
          ) : (
            <div className="evidence-stack">
              <div>
                <p className="section-label">Evidence Transactions</p>
                {focusedMessage.evidence?.length ? (
                  <div className="evidence-table">
                    {focusedMessage.evidence.map((row) => (
                      <div className="evidence-row" key={`${focusedMessage.id}-${row.transaction_id}`}>
                        <span>#{row.transaction_id}</span>
                        <span>{row.date}</span>
                        <span>{row.merchant || "-"}</span>
                        <span>{row.category || "Other"}</span>
                        <strong>{formatCurrency(row.amount)}</strong>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="muted-text">No evidence returned for this answer.</p>
                )}
              </div>

              <div>
                <p className="section-label">Retrieval Scores</p>
                {focusedMessage.retrieval?.length ? (
                  <div className="retrieval-list">
                    {focusedMessage.retrieval.slice(0, 8).map((item) => (
                      <div className="retrieval-item" key={`${focusedMessage.id}-${item.rank}-${item.source_id}`}>
                        <div>
                          <strong>{item.source_type}</strong>
                          <p className="muted-text">{item.source_id}</p>
                        </div>
                        <Badge tone="info">Score {Number(item.score).toFixed(3)}</Badge>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="muted-text">No retrieval debug data for this message.</p>
                )}
              </div>

              <div>
                <p className="section-label">Citations</p>
                {focusedMessage.citations?.length ? (
                  <p className="muted-text">{focusedMessage.citations.join(", ")}</p>
                ) : (
                  <p className="muted-text">No citations were attached.</p>
                )}
              </div>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
