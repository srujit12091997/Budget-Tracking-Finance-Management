from collections import defaultdict
from datetime import date, timedelta

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.db import models
from app.core.time import utc_today, utcnow


def _to_date(value: str | None, default: date) -> date:
    if not value:
        return default
    return date.fromisoformat(value)


def _resolve_window(start_date: str | None, end_date: str | None, default_days: int = 365) -> tuple[date, date]:
    today = utc_today()
    end_dt = _to_date(end_date, today)
    start_dt = _to_date(start_date, end_dt - timedelta(days=default_days))
    return start_dt, end_dt


def refresh_monthly_summaries(
    session: Session,
    user_id: int,
    periods: set[tuple[int, int]] | None = None,
) -> None:
    txs = session.scalars(
        select(models.Transaction)
        .where(models.Transaction.user_id == user_id)
        .order_by(models.Transaction.txn_date.asc(), models.Transaction.id.asc())
    ).all()

    grouped: dict[tuple[int, int], list[models.Transaction]] = defaultdict(list)
    for tx in txs:
        grouped[(tx.year, tx.month)].append(tx)

    existing = {
        (row.year, row.month): row
        for row in session.scalars(
            select(models.MonthlySummary).where(models.MonthlySummary.user_id == user_id)
        ).all()
    }

    prev_closing: float | None = None
    active_keys: set[tuple[int, int]] = set()
    for year, month in sorted(grouped):
        if periods and (year, month) not in periods:
            continue
        items = grouped[(year, month)]
        active_keys.add((year, month))

        total_credits = sum(float(tx.amount or 0) for tx in items if tx.direction == "credit")
        total_debits = sum(float(tx.amount or 0) for tx in items if tx.direction == "debit")
        first_tx = items[0]
        last_tx = items[-1]

        is_estimated = False
        opening_balance: float | None = None
        if first_tx.balance_after is not None:
            opening_balance = float(first_tx.balance_after) - float(first_tx.signed_amount)
        elif prev_closing is not None:
            opening_balance = prev_closing
            is_estimated = True

        if last_tx.balance_after is not None:
            closing_balance = float(last_tx.balance_after)
        elif opening_balance is not None:
            closing_balance = opening_balance + total_credits - total_debits
            is_estimated = True
        else:
            closing_balance = None
            is_estimated = True

        summary = existing.get((year, month))
        if summary is None:
            summary = models.MonthlySummary(
                user_id=user_id,
                year=year,
                month=month,
            )
            session.add(summary)
        summary.opening_balance = opening_balance
        summary.total_credits = total_credits
        summary.total_debits = total_debits
        summary.closing_balance = closing_balance
        summary.transaction_count = len(items)
        summary.is_balance_estimated = is_estimated
        summary.updated_at = utcnow()

        if closing_balance is not None:
            prev_closing = closing_balance

    if periods:
        stale_keys = periods.intersection(set(existing) - active_keys)
    else:
        stale_keys = set(existing) - active_keys
    for year, month in stale_keys:
        row = existing[(year, month)]
        session.delete(row)

    session.flush()


def get_monthly_summary(session: Session, user_id: int, year: int, month: int) -> dict | None:
    row = session.scalar(
        select(models.MonthlySummary)
        .where(models.MonthlySummary.user_id == user_id)
        .where(models.MonthlySummary.year == year)
        .where(models.MonthlySummary.month == month)
    )
    if not row:
        return None
    return {
        "year": row.year,
        "month": row.month,
        "opening_balance": None if row.opening_balance is None else float(row.opening_balance),
        "total_credits": float(row.total_credits or 0),
        "total_debits": float(row.total_debits or 0),
        "closing_balance": None if row.closing_balance is None else float(row.closing_balance),
        "transaction_count": row.transaction_count,
        "is_balance_estimated": row.is_balance_estimated,
    }


def get_monthly_balance_series(
    session: Session,
    user_id: int,
    start_date: str | None,
    end_date: str | None,
) -> list[dict]:
    start_dt, end_dt = _resolve_window(start_date, end_date, default_days=365)
    rows = session.scalars(
        select(models.MonthlySummary)
        .where(models.MonthlySummary.user_id == user_id)
        .where(
            (models.MonthlySummary.year > start_dt.year)
            | (
                (models.MonthlySummary.year == start_dt.year)
                & (models.MonthlySummary.month >= start_dt.month)
            )
        )
        .where(
            (models.MonthlySummary.year < end_dt.year)
            | (
                (models.MonthlySummary.year == end_dt.year)
                & (models.MonthlySummary.month <= end_dt.month)
            )
        )
        .order_by(models.MonthlySummary.year.asc(), models.MonthlySummary.month.asc())
    ).all()
    return [
        {
            "month": f"{row.year:04d}-{row.month:02d}",
            "opening_balance": None if row.opening_balance is None else float(row.opening_balance),
            "total_credits": float(row.total_credits or 0),
            "total_debits": float(row.total_debits or 0),
            "closing_balance": None if row.closing_balance is None else float(row.closing_balance),
        }
        for row in rows
    ]


def get_category_totals(
    session: Session,
    user_id: int,
    start_date: str | None,
    end_date: str | None,
) -> list[dict]:
    start_dt, end_dt = _resolve_window(start_date, end_date, default_days=365)
    rows = session.execute(
        select(
            models.Category.name,
            func.sum(models.Transaction.amount).label("total"),
            func.count(models.Transaction.id).label("tx_count"),
        )
        .select_from(models.Transaction)
        .join(models.Category, models.Transaction.category_id == models.Category.id, isouter=True)
        .where(models.Transaction.user_id == user_id)
        .where(models.Transaction.direction == "debit")
        .where(models.Transaction.txn_date >= start_dt)
        .where(models.Transaction.txn_date <= end_dt)
        .group_by(models.Category.name)
        .order_by(func.sum(models.Transaction.amount).desc())
    ).all()
    total_debits = sum(float(row.total or 0) for row in rows) or 1.0
    return [
        {
            "category": row.name or "Other",
            "total": round(float(row.total or 0), 2),
            "tx_count": int(row.tx_count or 0),
            "pct_of_debits": round((float(row.total or 0) / total_debits) * 100, 2),
        }
        for row in rows
    ]


def get_income_vs_expense(
    session: Session,
    user_id: int,
    start_date: str | None,
    end_date: str | None,
) -> list[dict]:
    series = get_monthly_balance_series(session, user_id, start_date=start_date, end_date=end_date)
    return [
        {
            "month": row["month"],
            "total_credits": row["total_credits"],
            "total_debits": row["total_debits"],
        }
        for row in series
    ]


def get_daily_trend(
    session: Session,
    user_id: int,
    start_date: str | None,
    end_date: str | None,
) -> list[dict]:
    start_dt, end_dt = _resolve_window(start_date, end_date, default_days=60)
    rows = session.execute(
        select(
            models.Transaction.txn_date.label("txn_date"),
            func.sum(
                case((models.Transaction.direction == "debit", models.Transaction.amount), else_=0)
            ).label("total_debits"),
            func.sum(
                case((models.Transaction.direction == "credit", models.Transaction.amount), else_=0)
            ).label("total_credits"),
        )
        .where(models.Transaction.user_id == user_id)
        .where(models.Transaction.txn_date >= start_dt)
        .where(models.Transaction.txn_date <= end_dt)
        .group_by(models.Transaction.txn_date)
        .order_by(models.Transaction.txn_date.asc())
    ).all()
    return [
        {
            "date": str(row.txn_date),
            "total_debits": round(float(row.total_debits or 0), 2),
            "total_credits": round(float(row.total_credits or 0), 2),
        }
        for row in rows
    ]


def get_dashboard_overview(
    session: Session,
    user_id: int,
    start_date: str | None,
    end_date: str | None,
) -> dict:
    start_dt, end_dt = _resolve_window(start_date, end_date, default_days=365)
    monthly_series = get_monthly_balance_series(session, user_id, start_date=start_date, end_date=end_date)
    category_breakdown = get_category_totals(session, user_id, start_date=start_date, end_date=end_date)
    income_vs_expense = get_income_vs_expense(session, user_id, start_date=start_date, end_date=end_date)
    daily_trend = get_daily_trend(session, user_id, start_date=start_date, end_date=end_date)

    total_credits = round(sum(row["total_credits"] for row in income_vs_expense), 2)
    total_debits = round(sum(row["total_debits"] for row in income_vs_expense), 2)
    opening_balance = monthly_series[0]["opening_balance"] if monthly_series else None
    ending_balance = monthly_series[-1]["closing_balance"] if monthly_series else None
    transaction_count = int(
        session.scalar(
            select(func.count(models.Transaction.id))
            .where(models.Transaction.user_id == user_id)
            .where(models.Transaction.txn_date >= start_dt)
            .where(models.Transaction.txn_date <= end_dt)
        )
        or 0
    )

    return {
        "period": {"start_date": str(start_dt), "end_date": str(end_dt)},
        "totals": {
            "opening_balance": opening_balance,
            "total_credits": total_credits,
            "total_debits": total_debits,
            "ending_balance": ending_balance,
            "transaction_count": transaction_count,
        },
        "monthly_balance_series": monthly_series,
        "category_breakdown": category_breakdown,
        "income_vs_expense": income_vs_expense,
        "daily_trend": daily_trend,
    }


def get_top_expense_month(session: Session, user_id: int) -> dict | None:
    row = session.execute(
        select(
            models.MonthlySummary.year,
            models.MonthlySummary.month,
            models.MonthlySummary.total_debits,
        )
        .where(models.MonthlySummary.user_id == user_id)
        .order_by(models.MonthlySummary.total_debits.desc())
        .limit(1)
    ).first()
    if not row:
        return None
    return {
        "year": int(row.year),
        "month": int(row.month),
        "total_debits": float(row.total_debits or 0),
    }
