.PHONY: backend frontend test eval sample db-upgrade db-downgrade db-current db-revision

backend:
	cd backend && uvicorn app.main:app --reload --port 8000

frontend:
	cd frontend && npm run dev

test:
	cd backend && pytest -q

eval:
	cd backend && python scripts/retrieval_eval.py && python scripts/hallucination_check.py

sample:
	cd backend && python scripts/load_sample_data.py

db-upgrade:
	cd backend && alembic upgrade head

db-downgrade:
	cd backend && alembic downgrade -1

db-current:
	cd backend && alembic current

db-revision:
	cd backend && alembic revision --autogenerate -m "$(msg)"
