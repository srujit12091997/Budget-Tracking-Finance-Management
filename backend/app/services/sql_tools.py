from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import models
from app.services.insights import (
    get_category_totals,
    get_dashboard_overview,
    get_monthly_summary,
    get_top_expense_month,
)
from app.services.retrieval import search_embeddings


def _safe_date(value: str | None) -> str | None:
    if not value:
        return None
    return str(date.fromisoformat(value))


def tool_get_dashboard_overview(
    session: Session,
    user_id: int,
    start_date: str | None = None,
    end_date: str | None = None,
) -> dict[str, Any]:
    return get_dashboard_overview(
        session,
        user_id=user_id,
        start_date=_safe_date(start_date),
        end_date=_safe_date(end_date),
    )


def tool_get_monthly_summary(
    session: Session,
    user_id: int,
    year: int,
    month: int,
) -> dict[str, Any]:
    summary = get_monthly_summary(session, user_id=user_id, year=year, month=month)
    if not summary:
        return {"found": False, "message": f"No monthly summary found for {year}-{month:02d}"}
    return {"found": True, "summary": summary}


def tool_get_top_expense_month(session: Session, user_id: int) -> dict[str, Any]:
    row = get_top_expense_month(session, user_id=user_id)
    if not row:
        return {"found": False, "message": "No monthly data found."}
    return {"found": True, "result": row}


def tool_get_category_totals(
    session: Session,
    user_id: int,
    start_date: str | None = None,
    end_date: str | None = None,
    category: str | None = None,
    limit: int = 10,
) -> dict[str, Any]:
    rows = get_category_totals(
        session,
        user_id=user_id,
        start_date=_safe_date(start_date),
        end_date=_safe_date(end_date),
    )
    if category:
        rows = [row for row in rows if category.lower() in row["category"].lower()]
    return {"items": rows[: max(limit, 1)]}


def tool_get_transactions(
    session: Session,
    user_id: int,
    start_date: str | None = None,
    end_date: str | None = None,
    category: str | None = None,
    merchant: str | None = None,
    direction: str | None = None,
    limit: int = 8,
    sort_by: str = "amount_desc",
) -> dict[str, Any]:
    query = (
        select(models.Transaction, models.Category.name)
        .join(models.Category, models.Transaction.category_id == models.Category.id, isouter=True)
        .where(models.Transaction.user_id == user_id)
    )
    if start_date:
        query = query.where(models.Transaction.txn_date >= date.fromisoformat(start_date))
    if end_date:
        query = query.where(models.Transaction.txn_date <= date.fromisoformat(end_date))
    if category:
        query = query.where(models.Category.name.ilike(f"%{category}%"))
    if merchant:
        query = query.where(models.Transaction.merchant.ilike(f"%{merchant}%"))
    if direction:
        query = query.where(models.Transaction.direction == direction.lower())

    if sort_by == "date_desc":
        query = query.order_by(models.Transaction.txn_date.desc(), models.Transaction.id.desc())
    elif sort_by == "date_asc":
        query = query.order_by(models.Transaction.txn_date.asc(), models.Transaction.id.asc())
    else:
        query = query.order_by(models.Transaction.amount.desc(), models.Transaction.id.desc())

    rows = session.execute(query.limit(max(limit, 1))).all()
    items = [
        {
            "transaction_id": tx.id,
            "date": str(tx.txn_date),
            "amount": float(tx.amount or 0),
            "direction": tx.direction,
            "merchant": tx.merchant,
            "category": category_name,
            "description": tx.description_raw,
        }
        for tx, category_name in rows
    ]
    return {"items": items}


def tool_semantic_search(
    session: Session,
    user_id: int,
    query: str,
    start_date: str | None = None,
    end_date: str | None = None,
    category: str | None = None,
    merchant: str | None = None,
    top_k: int = 8,
) -> dict[str, Any]:
    rows = search_embeddings(
        session,
        user_id=user_id,
        query=query,
        top_k=max(top_k, 1),
        rerank_k=max(top_k, 1),
        metadata_filters={
            "start_date": _safe_date(start_date),
            "end_date": _safe_date(end_date),
            "category": category,
            "merchant": merchant,
        },
    )
    items = [
        {
            "source_type": row.source_type,
            "source_id": row.source_id,
            "score": round(float(row.score), 6),
            "chunk_text": row.chunk_text,
            "transaction_ids": row.transaction_ids,
        }
        for row in rows
    ]
    return {"items": items}
