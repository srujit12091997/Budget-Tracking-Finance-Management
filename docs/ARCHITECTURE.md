# Architecture

## Runtime Topology
```text
React Frontend
  ├─ Upload Page
  ├─ Dashboard Page
  ├─ Transactions Page
  └─ Copilot Page
        |
        v
FastAPI Backend (/v1)
  ├─ Ingestion API
  ├─ Insights API
  ├─ Transactions API
  ├─ Chat/Copilot API
  └─ Retrieval Debug API
        |
        v
PostgreSQL (or SQLite fallback)
  ├─ users
  ├─ categories
  ├─ upload_jobs
  ├─ transactions
  ├─ monthly_summaries
  ├─ transaction_embeddings
  ├─ chat_sessions/chat_messages
  └─ feedback
```

## Request Flows

### 1) Ingestion Flow
1. Client uploads file to `POST /v1/ingest/upload`.
2. Backend creates `upload_jobs` row and queues background processing.
3. Parser extracts rows (CSV/XLSX/PDF).
4. Normalization maps fields and infers direction/category when needed.
5. Invalid rows are rejected with row-level reasons.
6. Valid rows are deduplicated and inserted into `transactions`.
7. Monthly summaries and retrieval embeddings are refreshed.
8. Client polls `GET /v1/ingest/jobs/{job_id}`.

### 2) Analytics Flow
1. Frontend requests `GET /v1/insights/dashboard`.
2. Backend computes date-window aggregates from `transactions` and `monthly_summaries`.
3. Response includes:
   - balances
   - category totals
   - income vs expense series
   - daily trend series
4. Frontend renders the selected visualization mode (pie/bar/line/table).

### 3) Copilot Flow
1. Frontend sends question to `POST /v1/chat/sessions/{id}/messages`.
2. Backend uses deterministic orchestrator by default.
3. Optional LLM tool-calling planner can be enabled.
4. Tool outputs are converted into:
   - answer text
   - metrics object
   - evidence rows
   - citation IDs
   - optional chart spec
5. Message and tool traces are stored in chat tables.

## Design Principles
- Keep financial numbers deterministic and server-calculated.
- Keep AI responses grounded in persisted data.
- Keep ingestion fault-tolerant with explicit rejection diagnostics.
- Keep frontend simple: one analytics source powering all chart modes.
