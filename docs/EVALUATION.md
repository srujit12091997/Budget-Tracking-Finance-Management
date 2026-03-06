# Evaluation Plan

## Objectives
- Verify ingestion correctness on messy statement files.
- Verify analytics correctness for balance and category calculations.
- Verify copilot grounding (no unsupported claims).
- Track latency and evidence coverage.

## 1) Ingestion Accuracy
Dataset:
- Mixed CSV/Excel/PDF samples with known expected outputs.

Checks:
- Parsed row count vs expected.
- Rejected row reasons are explicit and actionable.
- Direction/amount normalization is correct.
- Deduplication behavior is stable.

## 2) Analytics Correctness
Use deterministic fixture data with expected monthly totals.

Checks:
- Opening/closing balance arithmetic.
- Credit/debit totals by month.
- Category totals over explicit date windows.
- Trend endpoints return stable ordering and values.

## 3) Retrieval Quality
Offline evaluation set format:
- `query -> expected transaction_ids`

Primary metrics:
- Precision@5
- Recall@20
- MRR

Script:
- `backend/scripts/retrieval_eval.py`

## 4) Hallucination / Grounding
Checks:
- Numeric claims can be traced to SQL/tool outputs.
- Evidence rows correspond to returned citation IDs.
- Unsupported claim rate stays below defined threshold.

Script:
- `backend/scripts/hallucination_check.py`

## 5) Runtime Metrics
Track in production:
- API success/error rates
- P95 latency per endpoint
- Copilot answers with citation coverage
- Ingestion completion/error rates per file format
