import os
from pathlib import Path

os.environ["DATABASE_URL"] = "sqlite:///./test_finance_copilot.db"
db_file = Path(__file__).resolve().parents[1] / "test_finance_copilot.db"
if db_file.exists():
    db_file.unlink()

from fastapi.testclient import TestClient

from app.main import app


def test_health_check():
    with TestClient(app) as client:
        response = client.get("/v1/health")
        assert response.status_code == 200
        payload = response.json()
        assert payload["status"] == "ok"
        assert payload["db"] in {"ok", "error"}


def test_end_to_end_ingestion_analytics_and_copilot():
    csv_payload = """date,amount,merchant,description,category,currency,direction,balance
2026-01-01,3200.00,Payroll Inc,Monthly salary,Income,USD,credit,7200.00
2026-01-03,1200.00,Landlord,Rent payment,Housing,USD,debit,6000.00
2026-01-07,86.20,Market Hub,Grocery run,Groceries,USD,debit,5913.80
2026-02-01,3200.00,Payroll Inc,Monthly salary,Income,USD,credit,9113.80
2026-02-05,95.40,Fresh Foods,Weekly groceries,Groceries,USD,debit,9018.40
2026-02-11,42.50,Star Cafe,Coffee and snacks,Food,USD,debit,8975.90
2026-03-01,3200.00,Payroll Inc,Monthly salary,Income,USD,credit,12175.90
2026-03-07,1400.00,Airline Co,Flight booking,Travel,USD,debit,10775.90
2026-03-15,640.00,Auto Care,Unexpected repair,Transport,USD,debit,10135.90
"""

    with TestClient(app) as client:
        upload_response = client.post(
            "/v1/ingest/upload",
            files={"file": ("sample.csv", csv_payload, "text/csv")},
            data={"user_id": "1"},
        )
        assert upload_response.status_code == 200
        job_id = upload_response.json()["job_id"]

        status_response = client.get(f"/v1/ingest/jobs/{job_id}")
        assert status_response.status_code == 200
        status = status_response.json()
        assert status["rows_inserted"] >= 9
        assert status["rows_rejected"] == 0

        categories_response = client.get("/v1/categories", params={"user_id": 1})
        assert categories_response.status_code == 200
        assert len(categories_response.json()["items"]) >= 3

        tx_response = client.get("/v1/transactions", params={"user_id": 1, "page_size": 20})
        assert tx_response.status_code == 200
        tx_payload = tx_response.json()
        assert tx_payload["total"] >= 9
        first_tx = tx_payload["items"][0]

        tx_detail = client.get(f"/v1/transactions/{first_tx['id']}", params={"user_id": 1})
        assert tx_detail.status_code == 200
        assert tx_detail.json()["id"] == first_tx["id"]

        dashboard_response = client.get("/v1/insights/dashboard", params={"user_id": 1})
        assert dashboard_response.status_code == 200
        dashboard = dashboard_response.json()
        assert "totals" in dashboard
        assert "category_breakdown" in dashboard
        assert len(dashboard["income_vs_expense"]) >= 1

        monthly_summary = client.get(
            "/v1/insights/monthly-summary",
            params={"user_id": 1, "year": 2026, "month": 3},
        )
        assert monthly_summary.status_code == 200
        assert monthly_summary.json()["total_debits"] >= 0

        category_totals = client.get(
            "/v1/insights/category-totals",
            params={"user_id": 1, "start_date": "2026-03-01", "end_date": "2026-03-31"},
        )
        assert category_totals.status_code == 200
        assert "items" in category_totals.json()

        create_session = client.post("/v1/chat/sessions", json={"user_id": 1, "title": "Copilot test"})
        assert create_session.status_code == 200
        session_id = create_session.json()["session_id"]

        copilot_response = client.post(
            f"/v1/chat/sessions/{session_id}/messages",
            json={"user_id": 1, "message": "Which month had the highest expenses?"},
        )
        assert copilot_response.status_code == 200
        answer_payload = copilot_response.json()
        assert "answer" in answer_payload
        assert "tool_trace" in answer_payload

        messages_response = client.get(f"/v1/chat/sessions/{session_id}/messages", params={"user_id": 1})
        assert messages_response.status_code == 200
        assert len(messages_response.json()["messages"]) >= 2

        retrieval_response = client.post(
            "/v1/retrieval/debug",
            json={"user_id": 1, "query": "grocery spending trend", "top_k": 10, "rerank_k": 5},
        )
        assert retrieval_response.status_code == 200
        assert "results" in retrieval_response.json()
