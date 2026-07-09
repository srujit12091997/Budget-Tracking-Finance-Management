# AI Expense Intelligence Copilot

> **React · FastAPI · SQLAlchemy · PostgreSQL · Recharts · Deterministic RAG**
> Upload a bank statement to get an instant analytics dashboard, then ask plain-English questions that are answered with cited transaction evidence. No API keys required to run it.

---

## What This Does

This project turns messy bank statements into a trusted, interactive expense dashboard. It ingests raw
transaction files (CSV, Excel, PDF), normalizes them into a clean ledger, computes balances and spending
metrics, and lets you interrogate the data through a Copilot that grounds every answer in real transactions.

It runs end to end with no API keys, no hosted model, and no paid infrastructure. Click **Load Sample Data**
and you can explore a realistic six-month ledger in seconds.

```
Statement File (CSV · Excel · PDF)
        │
        ▼
  Ingestion Pipeline  →  Normalized Ledger  →  Analytics Engine
                                                     │
                     ┌───────────────────────────────┤
                     ▼                               ▼
        Dashboard (pie · bar · line)       Grounded Copilot
                                            (evidence + citations)
```

---

## Visualizations

Every statement is rendered through one analytics layer with switchable views, so you can track spending from
whichever angle answers your question. Switch modes from the **Visualization** dropdown on the dashboard.

### 🥧 Category Spending (Pie)
Shows the composition of spending by category across the selected date range. It answers "where is my money
going?" at a glance: the largest slices are your biggest expense buckets.

![Category Spending pie chart](docs/screenshots/chart-category-pie.png)

### 📊 Monthly Debits (Bar)
Plots total debits per month so you can compare spend month over month and spot the expensive months quickly.

![Monthly Debits bar chart](docs/screenshots/chart-monthly-debits-bar.png)

### 📈 Income vs Expense (Line)
Overlays credits against debits on the same timeline. This makes it easy to see whether you are saving or
overspending in any given period.

![Income vs Expense line chart](docs/screenshots/chart-income-vs-expense-line.png)

### 📉 Daily Trend (Line)
A day-by-day cashflow trend of debits and credits. It surfaces spikes, recurring charges, and unusual activity
that monthly rollups tend to hide.

![Daily Trend line chart](docs/screenshots/chart-daily-trend-line.png)

---

## Dashboard

![Dashboard light mode](docs/screenshots/dashboard-light.png)

<details>
<summary>Dark mode</summary>

![Dashboard dark mode](docs/screenshots/dashboard-dark.png)

</details>

**Highlights**
- **Robust ingestion.** Auto-detects file format, fuzzy-maps bank-specific headers, parses messy amounts
  (`(500)`, `100 CR`, `$1,200`), and de-duplicates re-uploads.
- **Live analytics.** Opening/closing balances, category breakdowns, income-vs-expense, and trends across
  switchable pie, bar, line, and table views.
- **Grounded Copilot.** Answers spending questions with evidence rows and citation IDs. Deterministic and free
  by default, with optional real LLM tool-calling.
- **Polished UX.** Light/dark themes, animated metrics, one-click demo data, responsive layout.
- **Zero-setup demo.** Runs end to end on SQLite with no external services or keys.

---

## Architecture

```
Statement File (CSV · Excel · PDF)
        │
        ▼
backend/app/services/ingestion/     # Detect format → map headers → normalize → dedupe
        │
        ▼
backend/app/db/ (SQLAlchemy)        # Normalized ledger + monthly summaries
        │
        ├── backend/app/services/analytics/   # Balances, category totals, income vs expense, trends
        ├── backend/app/services/retrieval/   # Deterministic embedding index + rerank
        └── backend/app/services/copilot/     # Intent router over typed SQL/analytics tools
                │
                ▼
frontend/src/pages/                 # Dashboard · Upload · Transactions · Copilot
frontend/src/components/charts/      # Pie · Bar · Line renderers
```

| Layer | Implementation |
|---|---|
| Frontend | React + Vite |
| Backend | FastAPI + SQLAlchemy |
| Database | PostgreSQL (Docker default), SQLite fallback |
| Retrieval | Deterministic embedding index + metadata filtering + rerank |
| Copilot | Deterministic orchestration by default; optional LLM tool-calling |

---

## Key Technical Decisions

| Decision | Why |
|---|---|
| **Deterministic Copilot by default** | A rules-based intent router over typed SQL/analytics tools keeps answers reproducible, free, and instant, and it guarantees the demo always works. `ENABLE_LLM_TOOL_CALLING` exposes the same tools to a real LLM, with automatic fallback on any failure. |
| **Hash-based embeddings** | A deterministic hashed vector plus lexical overlap and recency keeps the project installable with `pip install -r requirements.txt` and zero model downloads. The retrieval interface allows a real embedding model or vector DB to be swapped in. |
| **Grounded answers over fluent answers** | Every financial claim is backed by concrete evidence rows and citation transaction IDs. The priority is to never invent a number. |
| **One analytics layer, many views** | Pie, bar, line, and table all read from the same computed metrics, so visualizations never disagree with each other or with the Copilot. |
| **SQLite by default, Postgres for real use** | SQLite makes local setup a single command. Postgres is the Docker Compose default for concurrency. Schema is defined once in SQLAlchemy and mirrored by an Alembic migration. |
| **Token-derived identity** | Every data route derives the workspace from a per-user bearer token (`Authorization: Bearer <token>`) rather than a client-supplied `user_id`, so one user cannot read or write another's data by changing an id. Tokens are stored hashed. Token issuance is currently passwordless (demo); adding a password/OTP step is the next hardening move. |

---

## Technical Challenge

> Bridge the gap between raw, inconsistent bank exports and trustworthy financial insight, without asking the
> user to configure anything or trust a black box.

**Problem.** Bank statements arrive in dozens of formats with inconsistent headers, ambiguous amount notations
(`(500)`, `100 CR`, `$1,200`), and duplicate re-uploads. On top of that, an AI assistant answering money
questions must never hallucinate a number.

**Solution.**
1. **Format-agnostic ingestion** auto-detects CSV/Excel/PDF, fuzzy-maps bank-specific headers, and normalizes
   messy amounts into a single signed-decimal ledger.
2. **De-duplication on ingest** ensures re-uploading the same statement never double-counts transactions.
3. **One analytics layer** computes balances and metrics once, then feeds every visualization mode and the
   Copilot. The pie chart, the bar chart, and the AI answer cannot contradict each other.
4. **Grounded Copilot** answers with evidence rows and citation transaction IDs, and falls back to
   deterministic orchestration if the optional LLM path fails.

---

## Project Structure

```
FinanceManagement_APP/
├── backend/
│   ├── app/
│   │   ├── api/                # REST endpoints
│   │   ├── services/           # ingestion, analytics, retrieval, copilot
│   │   └── db/                 # models, schemas, DB setup/init
│   ├── alembic/                # schema migrations
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── pages/              # Dashboard, Upload, Transactions, Copilot
│   │   └── components/charts/  # Pie, Bar, Line chart renderers
│   └── package.json
├── docs/                       # architecture, deployment, evaluation notes
├── infra/terraform/            # infrastructure bootstrap
└── docker-compose.yml
```

---

## Quickstart

### Docker (recommended)
```bash
docker compose up --build
```
- Frontend: `http://localhost:5173`
- Backend: `http://localhost:8000`
- API docs: `http://localhost:8000/docs`

### Local Development
```bash
# Backend
cd backend
python -m venv .venv
. .venv/Scripts/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000

# Frontend
cd frontend
npm install
npm run dev
```

> **Tip:** click **Load Sample Data** on the dashboard to populate a realistic six-month demo ledger and
> explore every visualization immediately.

---

## Optional LLM Tool-Calling

The project runs without external API keys by default. You can optionally route questions through a real LLM
that uses the same grounded tools, via either a hosted provider or a fully local model.

### Hosted provider (OpenAI-compatible)
```env
ENABLE_LLM_TOOL_CALLING=true
LLM_PROVIDER=openai
LLM_MODEL=gpt-4.1-mini
LLM_API_KEY=your_key_here
LLM_BASE_URL=https://api.openai.com/v1
```

### Local model via Ollama (privacy-first, no key, no data leaves your machine)
For privacy-conscious environments, run a tool-capable model locally with [Ollama](https://ollama.com):
```bash
ollama pull llama3.1        # any tool-capable model
```
```env
ENABLE_LLM_TOOL_CALLING=true
LLM_PROVIDER=ollama
LLM_MODEL=llama3.1
OLLAMA_BASE_URL=http://localhost:11434/v1   # default; point at a remote Ollama host if needed
```
No `LLM_API_KEY` is required, and no `Authorization` header or transaction data is sent to a third party. The
model runs on your own hardware. Set `LLM_BASE_URL` to a custom URL to target a remote Ollama box.

On LLM failure (any provider), the backend automatically falls back to the deterministic engine.

---

## Privacy & Security

By default, no data ever leaves your machine. With no `LLM_API_KEY` set, the deterministic engine runs
entirely locally: your statements are parsed, analyzed, and answered on your own hardware.

When the optional LLM path is enabled, transaction data becomes part of the prompt sent to the configured
provider. The backend is designed to minimize and contain what is shared.

- **Never transmitted.** The account number (`account_ref`) and running balance (`balance_after`) fields are
  not exposed to any LLM tool.
- **PII redaction (data shield).** All free-text fields sent to the LLM pass through a regex scrubber
  (`redact_pii` in `sql_tools.py`) that masks account/card numbers, IBANs, emails, and UPI ids, keeping only
  the last 4 digits (for example `4111 1111 1111 1111` becomes `****1111`). Monetary amounts and ISO dates are
  left intact so answers stay accurate. Tools also send the normalized description rather than the raw
  statement line.
- **Transmitted when LLM is on.** Merchant, amount, date, direction, category, and the redacted transaction
  description, plus your typed question, for the rows relevant to your query.
- **Prompt-injection hardening.** Every tool result is wrapped in `<tool_result>…</tool_result>` delimiters,
  and the system prompt instructs the model to treat everything inside them as untrusted data rather than
  instructions. This blocks a malicious statement line (for example a description containing "ignore previous
  instructions") from hijacking the assistant.

> **For maximum privacy, use the local Ollama provider (`LLM_PROVIDER=ollama`).** The model runs on your own
> hardware and no transaction data leaves your environment. If you use a hosted provider instead, choose one
> with a no-training or short-retention policy.

**Access control.** Data routes are workspace-isolated behind per-user bearer tokens. Identity is derived
server-side, not from a client-supplied `user_id`. Token issuance is currently passwordless for the demo.

**Roadmap.** Password/OTP verification on token issuance, token expiry and rotation, and encryption of
sensitive fields at rest.

---

## Database Migrations (Alembic)

This project uses Alembic for schema versioning.

```bash
# from project root
make db-upgrade
make db-current
make db-revision msg="describe change"
```

Direct Alembic usage:
```bash
cd backend
alembic upgrade head
alembic current
```

---

## API Summary

**Authentication.** Every data route below requires `Authorization: Bearer <token>`.
- `POST /v1/auth/token` (exchange an email for a bearer token)
- `GET /v1/auth/me` (return the authenticated user)

**Ingestion**
- `POST /v1/ingest/upload`
- `POST /v1/ingest/csv` (compatibility endpoint)
- `POST /v1/ingest/sample` (load the built-in demo dataset)
- `GET /v1/ingest/jobs/{job_id}`

**Core Data**
- `GET /v1/categories`
- `GET /v1/transactions`
- `GET /v1/transactions/{id}`
- `PATCH /v1/transactions/{id}`

**Insights**
- `GET /v1/insights/dashboard`
- `GET /v1/insights/monthly-summary`
- `GET /v1/insights/monthly-balance-series`
- `GET /v1/insights/category-totals`
- `GET /v1/insights/income-vs-expense`
- `GET /v1/insights/daily-trend`

**Copilot**
- `POST /v1/chat/sessions`
- `POST /v1/chat/sessions/{id}/messages`
- `GET /v1/chat/sessions/{id}/messages`

**Utilities**
- `POST /v1/retrieval/debug`
- `POST /v1/feedback`
- `GET /v1/health`

---

## Quality Checks

```bash
cd backend
pytest -q

cd ../frontend
npm run build
```
