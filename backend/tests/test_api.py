import os
from pathlib import Path

os.environ["DATABASE_URL"] = "sqlite:///./test_finance_copilot.db"
db_file = Path(__file__).resolve().parents[1] / "test_finance_copilot.db"
if db_file.exists():
    db_file.unlink()

from fastapi.testclient import TestClient

from app.main import app


def _auth_headers(client: TestClient, email: str) -> dict:
    response = client.post("/v1/auth/token", json={"email": email})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_health_check():
    with TestClient(app) as client:
        response = client.get("/v1/health")
        assert response.status_code == 200
        payload = response.json()
        assert payload["status"] == "ok"
        assert payload["db"] in {"ok", "error"}


def test_requests_without_token_are_rejected():
    with TestClient(app) as client:
        # No Authorization header -> 401, cannot reach any workspace data.
        assert client.get("/v1/transactions").status_code == 401
        assert client.get("/v1/insights/dashboard").status_code == 401
        assert client.get("/v1/categories").status_code == 401
        assert client.post("/v1/chat/sessions", json={"title": "x"}).status_code == 401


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
        headers = _auth_headers(client, "owner@test.dev")

        upload_response = client.post(
            "/v1/ingest/upload",
            files={"file": ("sample.csv", csv_payload, "text/csv")},
            headers=headers,
        )
        assert upload_response.status_code == 200
        job_id = upload_response.json()["job_id"]

        status_response = client.get(f"/v1/ingest/jobs/{job_id}")
        assert status_response.status_code == 200
        status = status_response.json()
        assert status["rows_inserted"] >= 9
        assert status["rows_rejected"] == 0

        categories_response = client.get("/v1/categories", headers=headers)
        assert categories_response.status_code == 200
        assert len(categories_response.json()["items"]) >= 3

        tx_response = client.get("/v1/transactions", params={"page_size": 20}, headers=headers)
        assert tx_response.status_code == 200
        tx_payload = tx_response.json()
        assert tx_payload["total"] >= 9
        first_tx = tx_payload["items"][0]

        tx_detail = client.get(f"/v1/transactions/{first_tx['id']}", headers=headers)
        assert tx_detail.status_code == 200
        assert tx_detail.json()["id"] == first_tx["id"]

        dashboard_response = client.get("/v1/insights/dashboard", headers=headers)
        assert dashboard_response.status_code == 200
        dashboard = dashboard_response.json()
        assert "totals" in dashboard
        assert "category_breakdown" in dashboard
        assert len(dashboard["income_vs_expense"]) >= 1

        monthly_summary = client.get(
            "/v1/insights/monthly-summary",
            params={"year": 2026, "month": 3},
            headers=headers,
        )
        assert monthly_summary.status_code == 200
        assert monthly_summary.json()["total_debits"] >= 0

        category_totals = client.get(
            "/v1/insights/category-totals",
            params={"start_date": "2026-03-01", "end_date": "2026-03-31"},
            headers=headers,
        )
        assert category_totals.status_code == 200
        assert "items" in category_totals.json()

        create_session = client.post("/v1/chat/sessions", json={"title": "Copilot test"}, headers=headers)
        assert create_session.status_code == 200
        session_id = create_session.json()["session_id"]

        copilot_response = client.post(
            f"/v1/chat/sessions/{session_id}/messages",
            json={"message": "Which month had the highest expenses?"},
            headers=headers,
        )
        assert copilot_response.status_code == 200
        answer_payload = copilot_response.json()
        assert "answer" in answer_payload
        assert "tool_trace" in answer_payload

        messages_response = client.get(f"/v1/chat/sessions/{session_id}/messages", headers=headers)
        assert messages_response.status_code == 200
        assert len(messages_response.json()["messages"]) >= 2

        retrieval_response = client.post(
            "/v1/retrieval/debug",
            json={"query": "grocery spending trend", "top_k": 10, "rerank_k": 5},
            headers=headers,
        )
        assert retrieval_response.status_code == 200
        assert "results" in retrieval_response.json()


def test_workspaces_are_isolated_by_token():
    """A second user's token must never see the first user's data or sessions."""
    with TestClient(app) as client:
        owner = _auth_headers(client, "isolation-owner@test.dev")
        client.post(
            "/v1/ingest/upload",
            files={"file": ("iso.csv", "date,amount,merchant,description,category,currency,direction,balance\n2026-04-01,500.00,Shop,Purchase,Shopping,USD,debit,100.00\n", "text/csv")},
            headers=owner,
        )

        # Owner has data.
        owner_tx = client.get("/v1/transactions", headers=owner).json()
        assert owner_tx["total"] >= 1

        # A different token is a different workspace and sees nothing.
        intruder = _auth_headers(client, "intruder@test.dev")
        intruder_tx = client.get("/v1/transactions", headers=intruder).json()
        assert intruder_tx["total"] == 0

        # Owner's chat session is not reachable with the intruder's token.
        session_id = client.post("/v1/chat/sessions", json={"title": "private"}, headers=owner).json()["session_id"]
        assert client.get(f"/v1/chat/sessions/{session_id}/messages", headers=intruder).status_code == 404
