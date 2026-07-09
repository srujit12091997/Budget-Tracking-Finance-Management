from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db import models
from app.db.schemas import (
    BalanceSummaryOut,
    CategoryTotalsOut,
    DailyTrendOut,
    DashboardOverviewOut,
    IncomeExpenseOut,
    MonthlyBalanceSeriesOut,
)
from app.db.session import get_db
from app.services.auth import get_current_user
from app.services.insights import (
    get_category_totals,
    get_daily_trend,
    get_dashboard_overview,
    get_income_vs_expense,
    get_monthly_balance_series,
    get_monthly_summary,
)


router = APIRouter(prefix="/insights")


@router.get("/dashboard", response_model=DashboardOverviewOut)
def dashboard_overview(
    current_user: models.User = Depends(get_current_user),
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> DashboardOverviewOut:
    payload = get_dashboard_overview(
        db,
        user_id=current_user.id,
        start_date=start_date,
        end_date=end_date,
    )
    return DashboardOverviewOut(**payload)


@router.get("/monthly-summary", response_model=BalanceSummaryOut)
def monthly_summary(
    current_user: models.User = Depends(get_current_user),
    year: int = Query(..., ge=2000, le=2100),
    month: int = Query(..., ge=1, le=12),
    db: Session = Depends(get_db),
) -> BalanceSummaryOut:
    summary = get_monthly_summary(db, user_id=current_user.id, year=year, month=month)
    if not summary:
        raise HTTPException(status_code=404, detail="Monthly summary not found")
    return BalanceSummaryOut(**summary)


@router.get("/monthly-balance-series", response_model=MonthlyBalanceSeriesOut)
def monthly_balance_series(
    current_user: models.User = Depends(get_current_user),
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> MonthlyBalanceSeriesOut:
    items = get_monthly_balance_series(
        db,
        user_id=current_user.id,
        start_date=start_date,
        end_date=end_date,
    )
    return MonthlyBalanceSeriesOut(items=items)


@router.get("/category-totals", response_model=CategoryTotalsOut)
def category_totals(
    current_user: models.User = Depends(get_current_user),
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> CategoryTotalsOut:
    items = get_category_totals(
        db,
        user_id=current_user.id,
        start_date=start_date,
        end_date=end_date,
    )
    return CategoryTotalsOut(items=items)


@router.get("/income-vs-expense", response_model=IncomeExpenseOut)
def income_vs_expense(
    current_user: models.User = Depends(get_current_user),
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> IncomeExpenseOut:
    items = get_income_vs_expense(
        db,
        user_id=current_user.id,
        start_date=start_date,
        end_date=end_date,
    )
    return IncomeExpenseOut(items=items)


@router.get("/daily-trend", response_model=DailyTrendOut)
def daily_trend(
    current_user: models.User = Depends(get_current_user),
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> DailyTrendOut:
    items = get_daily_trend(
        db,
        user_id=current_user.id,
        start_date=start_date,
        end_date=end_date,
    )
    return DailyTrendOut(items=items)


@router.get("/spend-by-category")
def spend_by_category_compat(
    current_user: models.User = Depends(get_current_user),
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict:
    items = get_category_totals(
        db,
        user_id=current_user.id,
        start_date=start_date,
        end_date=end_date,
    )
    totals = [
        {"category": row["category"], "amount": row["total"], "delta_pct": None}
        for row in items
    ]
    return {"totals": totals}
