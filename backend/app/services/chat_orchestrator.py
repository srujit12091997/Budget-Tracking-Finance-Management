import calendar
import re
from datetime import date, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import models
from app.core.time import utc_today
from app.services.insights import (
    get_category_totals,
    get_dashboard_overview,
    get_monthly_summary,
    get_top_expense_month,
)
from app.services.retrieval import search_embeddings


MONTH_BY_NAME = {name.lower(): idx for idx, name in enumerate(calendar.month_name) if name}
MONTH_BY_ABBR = {name.lower(): idx for idx, name in enumerate(calendar.month_abbr) if name}


def _month_bounds(year: int, month: int) -> tuple[date, date]:
    start = date(year, month, 1)
    if month == 12:
        end = date(year + 1, 1, 1) - timedelta(days=1)
    else:
        end = date(year, month + 1, 1) - timedelta(days=1)
    return start, end


def _extract_month_year(message: str) -> tuple[int | None, int | None]:
    lowered = message.lower()
    iso_match = re.search(r"(20\d{2})[-/](0?[1-9]|1[0-2])", lowered)
    if iso_match:
        return int(iso_match.group(1)), int(iso_match.group(2))

    name_match = re.search(
        r"(january|february|march|april|may|june|july|august|september|october|november|december|"
        r"jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec)\s*(20\d{2})?",
        lowered,
    )
    if not name_match:
        return None, None

    token = name_match.group(1).lower()
    year_token = name_match.group(2)
    month = MONTH_BY_NAME.get(token) or MONTH_BY_ABBR.get(token)
    year = int(year_token) if year_token else utc_today().year
    return year, month


def _resolve_window(message: str, context: dict[str, Any] | None) -> tuple[date, date]:
    context = context or {}
    if context.get("start_date") and context.get("end_date"):
        return date.fromisoformat(context["start_date"]), date.fromisoformat(context["end_date"])

    lowered = message.lower()
    today = utc_today()
    if "last month" in lowered:
        month = today.month - 1
        year = today.year
        if month == 0:
            month = 12
            year -= 1
        return _month_bounds(year, month)
    if "this month" in lowered:
        return _month_bounds(today.year, today.month)

    year, month = _extract_month_year(message)
    if year and month:
        return _month_bounds(year, month)

    if context.get("year") and context.get("month"):
        return _month_bounds(int(context["year"]), int(context["month"]))

    return today - timedelta(days=30), today


def _intent(message: str) -> str:
    lower = message.lower()
    if "highest" in lower and ("expense" in lower or "spend" in lower) and "month" in lower:
        return "highest_expense_month"
    if "why was" in lower and "expensive" in lower:
        return "why_expensive"
    if "opening" in lower and "closing" in lower and "balance" in lower:
        return "month_balance"
    if "breakdown" in lower and ("spend" in lower or "expense" in lower):
        return "monthly_breakdown"
    if "how much" in lower and "spend" in lower:
        return "category_total"
    if "trend" in lower or "over time" in lower:
        return "trend"
    return "retrieval"


def _get_category_from_message(session: Session, user_id: int, message: str, fallback: str | None) -> str | None:
    if fallback:
        return fallback.strip().title()
    lowered = message.lower()
    categories = session.scalars(
        select(models.Category)
        .where((models.Category.user_id == user_id) | models.Category.user_id.is_(None))
    ).all()
    for category in sorted(categories, key=lambda row: len(row.name), reverse=True):
        if category.name.lower() in lowered:
            return category.name

    on_match = re.search(r"spend on ([a-z ]+?)(?: last month| this month| in |$)", lowered)
    if on_match:
        return on_match.group(1).strip().title()
    return None


def _fetch_evidence_rows(
    session: Session,
    user_id: int,
    start_dt: date,
    end_dt: date,
    category: str | None = None,
    merchant: str | None = None,
    limit: int = 8,
) -> list[dict]:
    query = (
        select(models.Transaction, models.Category.name)
        .join(models.Category, models.Transaction.category_id == models.Category.id, isouter=True)
        .where(models.Transaction.user_id == user_id)
        .where(models.Transaction.txn_date >= start_dt)
        .where(models.Transaction.txn_date <= end_dt)
    )
    if category:
        query = query.where(models.Category.name.ilike(f"%{category}%"))
    if merchant:
        query = query.where(models.Transaction.merchant.ilike(f"%{merchant}%"))
    rows = session.execute(
        query.order_by(models.Transaction.amount.desc()).limit(limit)
    ).all()
    evidence = []
    for tx, category_name in rows:
        evidence.append(
            {
                "transaction_id": tx.id,
                "date": str(tx.txn_date),
                "amount": float(tx.amount or 0),
                "direction": tx.direction,
                "merchant": tx.merchant,
                "category": category_name,
                "description": tx.description_raw,
            }
        )
    return evidence


def _build_chart(chart_type: str, title: str, x_label: str, y_label: str, series: list[dict]) -> dict:
    return {
        "chart_type": chart_type,
        "title": title,
        "x_label": x_label,
        "y_label": y_label,
        "series": series,
    }


def _category_chart(category_rows: list[dict], title: str) -> dict:
    return _build_chart(
        chart_type="pie",
        title=title,
        x_label="Category",
        y_label="Amount",
        series=[
            {
                "name": "Debits",
                "points": [{"x": row["category"], "y": float(row["total"]), "label": f"{row['pct_of_debits']}%"} for row in category_rows[:8]],
            }
        ],
    )


def _income_expense_chart(overview: dict, title: str) -> dict:
    credit_points = [{"x": row["month"], "y": float(row["total_credits"])} for row in overview["income_vs_expense"]]
    debit_points = [{"x": row["month"], "y": float(row["total_debits"])} for row in overview["income_vs_expense"]]
    return _build_chart(
        chart_type="bar",
        title=title,
        x_label="Month",
        y_label="Amount",
        series=[
            {"name": "Credits", "points": credit_points},
            {"name": "Debits", "points": debit_points},
        ],
    )


def _trend_chart(overview: dict, title: str) -> dict:
    points = [{"x": row["month"], "y": float(row["total_debits"])} for row in overview["income_vs_expense"]]
    return _build_chart(
        chart_type="line",
        title=title,
        x_label="Month",
        y_label="Debits",
        series=[{"name": "Monthly Debits", "points": points}],
    )


def _parse_month_context(message: str, context: dict[str, Any] | None) -> tuple[int | None, int | None]:
    context = context or {}
    if context.get("year") and context.get("month"):
        return int(context["year"]), int(context["month"])
    year, month = _extract_month_year(message)
    return year, month


def _row_for_category(category_rows: list[dict], category_name: str) -> dict | None:
    for row in category_rows:
        if row["category"].lower() == category_name.lower():
            return row
    return None


def _previous_month(year: int, month: int) -> tuple[int, int]:
    if month == 1:
        return year - 1, 12
    return year, month - 1


def generate_copilot_answer(
    session: Session,
    user_id: int,
    message: str,
    context: dict[str, Any] | None = None,
) -> dict:
    context = context or {}
    intent = _intent(message)
    start_dt, end_dt = _resolve_window(message, context)
    tool_trace: list[dict] = []

    if intent == "highest_expense_month":
        top_month = get_top_expense_month(session, user_id=user_id)
        tool_trace.append({"tool": "get_top_expense_month", "args": {"user_id": user_id}})
        if not top_month:
            return {
                "answer": "I could not find expense history yet. Upload transactions first.",
                "metrics": {},
                "citations": [],
                "evidence": [],
                "chart": None,
                "tool_trace": tool_trace,
            }
        year = int(top_month["year"])
        month = int(top_month["month"])
        month_start, month_end = _month_bounds(year, month)
        evidence = _fetch_evidence_rows(session, user_id, month_start, month_end, limit=6)
        overview = get_dashboard_overview(session, user_id, start_date=None, end_date=None)
        answer = (
            f"The highest-expense month is {year}-{month:02d} with total debits of "
            f"${float(top_month['total_debits']):,.2f}."
        )
        return {
            "answer": answer,
            "metrics": {
                "year": year,
                "month": f"{year}-{month:02d}",
                "total_debits": float(top_month["total_debits"]),
            },
            "citations": [row["transaction_id"] for row in evidence],
            "evidence": evidence,
            "chart": _trend_chart(overview, title="Monthly Expense Trend"),
            "tool_trace": tool_trace,
        }

    if intent == "month_balance":
        year, month = _parse_month_context(message, context)
        if not year or not month:
            year, month = start_dt.year, start_dt.month
        summary = get_monthly_summary(session, user_id=user_id, year=year, month=month)
        tool_trace.append({"tool": "get_monthly_summary", "args": {"year": year, "month": month}})
        if not summary:
            return {
                "answer": f"No monthly summary found for {year}-{month:02d}.",
                "metrics": {},
                "citations": [],
                "evidence": [],
                "chart": None,
                "tool_trace": tool_trace,
            }
        month_start, month_end = _month_bounds(year, month)
        evidence = _fetch_evidence_rows(session, user_id, month_start, month_end, limit=6)
        opening_text = "N/A" if summary["opening_balance"] is None else f"${summary['opening_balance']:,.2f}"
        closing_text = "N/A" if summary["closing_balance"] is None else f"${summary['closing_balance']:,.2f}"
        answer = (
            f"For {year}-{month:02d}: opening balance {opening_text}, "
            f"credits ${summary['total_credits']:,.2f}, debits ${summary['total_debits']:,.2f}, "
            f"closing balance {closing_text}."
        )
        chart = _build_chart(
            chart_type="bar",
            title=f"Income vs Expense ({year}-{month:02d})",
            x_label="Type",
            y_label="Amount",
            series=[
                {
                    "name": f"{year}-{month:02d}",
                    "points": [
                        {"x": "Credits", "y": float(summary["total_credits"])},
                        {"x": "Debits", "y": float(summary["total_debits"])},
                    ],
                }
            ],
        )
        return {
            "answer": answer,
            "metrics": summary,
            "citations": [row["transaction_id"] for row in evidence],
            "evidence": evidence,
            "chart": chart,
            "tool_trace": tool_trace,
        }

    if intent in {"monthly_breakdown", "category_total", "why_expensive"}:
        year, month = _parse_month_context(message, context)
        if year and month:
            start_dt, end_dt = _month_bounds(year, month)

        category_rows = get_category_totals(
            session,
            user_id=user_id,
            start_date=str(start_dt),
            end_date=str(end_dt),
        )
        tool_trace.append(
            {
                "tool": "get_category_totals",
                "args": {"start_date": str(start_dt), "end_date": str(end_dt)},
            }
        )

        if intent == "category_total":
            category_name = _get_category_from_message(session, user_id, message, fallback=context.get("category"))
            if not category_name:
                answer = "Please specify a category, for example: 'How much did I spend on Food last month?'"
                return {
                    "answer": answer,
                    "metrics": {},
                    "citations": [],
                    "evidence": [],
                    "chart": _category_chart(category_rows, title="Category Spending"),
                    "tool_trace": tool_trace,
                }
            row = _row_for_category(category_rows, category_name) or {
                "category": category_name,
                "total": 0.0,
                "tx_count": 0,
                "pct_of_debits": 0.0,
            }
            evidence = _fetch_evidence_rows(
                session,
                user_id=user_id,
                start_dt=start_dt,
                end_dt=end_dt,
                category=category_name,
                limit=8,
            )
            answer = (
                f"You spent ${float(row['total']):,.2f} on {category_name} between "
                f"{start_dt} and {end_dt} across {int(row['tx_count'])} transactions."
            )
            return {
                "answer": answer,
                "metrics": {
                    "category": category_name,
                    "total": float(row["total"]),
                    "tx_count": int(row["tx_count"]),
                    "period_start": str(start_dt),
                    "period_end": str(end_dt),
                },
                "citations": [item["transaction_id"] for item in evidence],
                "evidence": evidence,
                "chart": _category_chart(category_rows, title=f"Spending Breakdown ({start_dt} to {end_dt})"),
                "tool_trace": tool_trace,
            }

        if intent == "monthly_breakdown":
            title_month = f"{start_dt.year}-{start_dt.month:02d}"
            top_lines = [f"{row['category']}: ${float(row['total']):,.2f}" for row in category_rows[:5]]
            evidence = _fetch_evidence_rows(session, user_id, start_dt, end_dt, limit=8)
            answer = f"Spending breakdown for {title_month}:\n" + "\n".join(top_lines)
            return {
                "answer": answer,
                "metrics": {
                    "month": title_month,
                    "total_debits": round(sum(float(row["total"]) for row in category_rows), 2),
                },
                "citations": [item["transaction_id"] for item in evidence],
                "evidence": evidence,
                "chart": _category_chart(category_rows, title=f"{title_month} Category Breakdown"),
                "tool_trace": tool_trace,
            }

        if year is None or month is None:
            year, month = start_dt.year, start_dt.month
        prev_year, prev_month = _previous_month(year, month)
        prev_start, prev_end = _month_bounds(prev_year, prev_month)
        prev_rows = get_category_totals(
            session,
            user_id=user_id,
            start_date=str(prev_start),
            end_date=str(prev_end),
        )
        tool_trace.append(
            {
                "tool": "get_category_totals",
                "args": {"start_date": str(prev_start), "end_date": str(prev_end)},
            }
        )
        prev_map = {row["category"]: float(row["total"]) for row in prev_rows}
        deltas = []
        for row in category_rows:
            current = float(row["total"])
            previous = prev_map.get(row["category"], 0.0)
            deltas.append((row["category"], current - previous, current, previous))
        deltas.sort(key=lambda item: item[1], reverse=True)
        drivers = [item for item in deltas if item[1] > 0][:3]
        driver_text = (
            ", ".join(f"{name} (+${delta:,.2f})" for name, delta, _, _ in drivers)
            if drivers
            else "no major category increase"
        )
        evidence = _fetch_evidence_rows(session, user_id, start_dt, end_dt, limit=8)
        answer = (
            f"{year}-{month:02d} was expensive mainly due to {driver_text} "
            f"compared with {prev_year}-{prev_month:02d}."
        )
        comparison_points = []
        for name, _, current, previous in deltas[:6]:
            comparison_points.append({"x": name, "y": current, "label": "Current"})
            comparison_points.append({"x": name, "y": previous, "label": "Previous"})
        chart = _build_chart(
            chart_type="bar",
            title=f"Why {year}-{month:02d} Was Expensive",
            x_label="Category",
            y_label="Amount",
            series=[
                {
                    "name": f"{year}-{month:02d} vs {prev_year}-{prev_month:02d}",
                    "points": comparison_points,
                }
            ],
        )
        return {
            "answer": answer,
            "metrics": {
                "month": f"{year}-{month:02d}",
                "previous_month": f"{prev_year}-{prev_month:02d}",
                "drivers": [driver[0] for driver in drivers],
            },
            "citations": [item["transaction_id"] for item in evidence],
            "evidence": evidence,
            "chart": chart,
            "tool_trace": tool_trace,
        }

    if intent == "trend":
        overview = get_dashboard_overview(session, user_id=user_id, start_date=None, end_date=None)
        tool_trace.append({"tool": "get_dashboard_overview", "args": {"lookback": "12m"}})
        values = [row["total_debits"] for row in overview["income_vs_expense"]]
        if len(values) >= 2:
            change = values[-1] - values[0]
            direction = "increased" if change > 0 else "decreased"
            trend_text = f"Monthly expenses {direction} by ${abs(change):,.2f} over the visible period."
        else:
            trend_text = "Not enough monthly data to calculate a trend yet."
        return {
            "answer": trend_text,
            "metrics": overview["totals"],
            "citations": [],
            "evidence": [],
            "chart": _trend_chart(overview, title="Expense Trend Over Time"),
            "tool_trace": tool_trace,
        }

    metadata_filters = {
        "start_date": str(start_dt),
        "end_date": str(end_dt),
        "merchant": context.get("merchant"),
        "category": context.get("category"),
    }
    rows = search_embeddings(
        session,
        user_id=user_id,
        query=message,
        top_k=20,
        rerank_k=8,
        metadata_filters=metadata_filters,
    )
    tool_trace.append({"tool": "search_embeddings", "args": metadata_filters})
    citations = sorted({tx_id for row in rows for tx_id in row.transaction_ids})[:15]
    if not rows:
        return {
            "answer": "I could not find relevant transactions for that question.",
            "metrics": {},
            "citations": [],
            "evidence": [],
            "chart": None,
            "tool_trace": tool_trace,
        }

    tx_rows = session.execute(
        select(models.Transaction, models.Category.name)
        .join(models.Category, models.Transaction.category_id == models.Category.id, isouter=True)
        .where(models.Transaction.user_id == user_id)
        .where(models.Transaction.id.in_(citations))
        .order_by(models.Transaction.amount.desc())
        .limit(8)
    ).all()
    evidence = [
        {
            "transaction_id": tx.id,
            "date": str(tx.txn_date),
            "amount": float(tx.amount or 0),
            "direction": tx.direction,
            "merchant": tx.merchant,
            "category": category_name,
            "description": tx.description_raw,
        }
        for tx, category_name in tx_rows
    ]
    evidence_lines = [f"{item['date']} | {item['merchant'] or 'Unknown'} | ${item['amount']:,.2f}" for item in evidence[:5]]
    answer = "Most relevant supporting transactions:\n" + "\n".join(evidence_lines)
    return {
        "answer": answer,
        "metrics": {"matches": len(rows)},
        "citations": citations,
        "evidence": evidence,
        "chart": None,
        "tool_trace": tool_trace,
    }
