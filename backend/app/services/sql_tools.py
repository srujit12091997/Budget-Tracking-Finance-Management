import re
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


# --- PII redaction (Tier 1 data shield) -------------------------------------
# Masks sensitive identifiers embedded in free-text statement fields before any
# data is handed to an external LLM. Monetary amounts and ISO dates are left
# intact so analytics answers stay accurate.

_IBAN_RE = re.compile(r"\b([A-Z]{2})\d{2}[A-Z0-9]{10,30}\b")
_CARD_RE = re.compile(r"\b\d(?:[ -]?\d){12,18}\b")        # 13-19 digit card / PAN, incl. spaced/hyphenated
_HANDLE_RE = re.compile(r"\b[\w.+-]+@[\w.+-]+\b")          # emails and UPI ids (user@provider)
_LONG_DIGITS_RE = re.compile(r"\b\d{7,}\b")               # account / reference numbers (7+ digits)


def _mask_digits(match: re.Match) -> str:
    digits = re.sub(r"\D", "", match.group(0))
    if len(digits) <= 4:
        return match.group(0)
    return "****" + digits[-4:]


def _mask_iban(match: re.Match) -> str:
    return f"{match.group(1)}**{match.group(0)[-4:]}"


def _mask_handle(match: re.Match) -> str:
    local, _, domain = match.group(0).partition("@")
    return f"{local[:1] or '*'}***@{domain}"


def redact_pii(text: str | None) -> str | None:
    """Mask account/card numbers, IBANs, emails and UPI ids in free text."""
    if not text:
        return text
    text = _IBAN_RE.sub(_mask_iban, text)
    text = _CARD_RE.sub(_mask_digits, text)
    text = _HANDLE_RE.sub(_mask_handle, text)
    text = _LONG_DIGITS_RE.sub(_mask_digits, text)
    return text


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
            "merchant": redact_pii(tx.merchant),
            "category": category_name,
            "description": redact_pii(tx.description_norm or tx.description_raw),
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
            "chunk_text": redact_pii(row.chunk_text),
            "transaction_ids": row.transaction_ids,
        }
        for row in rows
    ]
    return {"items": items}
