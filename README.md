# AI Expense Intelligence Copilot

AI Expense Intelligence Copilot is a full-stack expense analytics application that ingests transaction files, builds a normalized ledger, computes reporting metrics, and supports evidence-backed Q&A over the same dataset.

## Product Scope
- Upload and parse transaction files (CSV, Excel, PDF).
- Normalize transactions into a consistent ledger model.
- Compute opening balance, credits, debits, and ending balance.
- Support month/year/date-window reporting views.
- Expose switchable visualizations (pie, bar, line, table) from one analytics layer.
- Provide grounded Copilot responses with transaction evidence and citation IDs.

## System Overview
| Layer | Implementation |
|---|---|
| Frontend | React + Vite |
| Backend | FastAPI + SQLAlchemy |
| Database | PostgreSQL (Docker default), SQLite fallback |
| Retrieval | Deterministic embedding index + metadata filtering + rerank |
| Copilot | Deterministic orchestration by default; optional LLM tool-calling |

## Key Workflows
1. User uploads a statement file.
2. Ingestion pipeline detects format, maps headers, normalizes rows, and persists valid transactions.
3. Monthly summaries and retrieval chunks are refreshed.
4. Dashboard queries analytics endpoints and renders one selected visualization mode.
5. Copilot answers questions using backend tools and returns evidence/citations.

## Repository Layout
- `backend/app/api`: REST endpoints.
- `backend/app/services`: ingestion, analytics, retrieval, copilot orchestration.
- `backend/app/db`: models, schemas, DB setup/init.
- `frontend/src/pages`: Dashboard, Upload, Transactions, Copilot views.
- `frontend/src/components/charts`: chart components.
- `docs`: architecture, deployment, and evaluation notes.
- `infra/terraform`: infrastructure bootstrap definitions.

## Quick Setup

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

## Optional LLM Tool-Calling
The project runs without external API keys by default.

To enable LLM planning:
```env
ENABLE_LLM_TOOL_CALLING=true
LLM_MODEL=gpt-4.1-mini
LLM_API_KEY=your_key_here
LLM_BASE_URL=https://api.openai.com/v1
LLM_TIMEOUT_SECONDS=30
```

On LLM failure, backend falls back to deterministic orchestration.

## Database Migrations (Alembic)
This project uses Alembic for schema versioning.

Useful commands:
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

## API Summary

### Ingestion
- `POST /v1/ingest/upload`
- `POST /v1/ingest/csv` (compatibility endpoint)
- `GET /v1/ingest/jobs/{job_id}`

### Core Data
- `GET /v1/categories`
- `GET /v1/transactions`
- `GET /v1/transactions/{id}`
- `PATCH /v1/transactions/{id}`

### Insights
- `GET /v1/insights/dashboard`
- `GET /v1/insights/monthly-summary`
- `GET /v1/insights/monthly-balance-series`
- `GET /v1/insights/category-totals`
- `GET /v1/insights/income-vs-expense`
- `GET /v1/insights/daily-trend`

### Copilot
- `POST /v1/chat/sessions`
- `POST /v1/chat/sessions/{id}/messages`
- `GET /v1/chat/sessions/{id}/messages`

### Utilities
- `POST /v1/retrieval/debug`
- `POST /v1/feedback`
- `GET /v1/health`

## Quality Checks
```bash
cd backend
pytest -q

cd ../frontend
npm run build
```
