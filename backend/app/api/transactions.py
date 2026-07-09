from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import models
from app.db.schemas import TransactionListOut, TransactionOut, TransactionPatchIn
from app.db.session import get_db
from app.services.auth import get_current_user
from app.services.utils import get_or_create_category


router = APIRouter(prefix="/transactions")


@router.get("", response_model=TransactionListOut)
def list_transactions(
    current_user: models.User = Depends(get_current_user),
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    year: int | None = Query(default=None, ge=2000, le=2100),
    month: int | None = Query(default=None, ge=1, le=12),
    direction: str | None = Query(default=None),
    category: str | None = Query(default=None),
    merchant: str | None = Query(default=None),
    search: str | None = Query(default=None),
    min_amount: float | None = Query(default=None, ge=0),
    max_amount: float | None = Query(default=None, ge=0),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=200),
    db: Session = Depends(get_db),
) -> TransactionListOut:
    if min_amount is not None and max_amount is not None and min_amount > max_amount:
        raise HTTPException(status_code=400, detail="min_amount cannot be greater than max_amount")

    query = (
        select(models.Transaction, models.Category.name)
        .join(models.Category, models.Transaction.category_id == models.Category.id, isouter=True)
        .where(models.Transaction.user_id == current_user.id)
    )
    count_query = select(func.count(models.Transaction.id)).where(models.Transaction.user_id == current_user.id)

    if start_date:
        start_dt = date.fromisoformat(start_date)
        query = query.where(models.Transaction.txn_date >= start_dt)
        count_query = count_query.where(models.Transaction.txn_date >= start_dt)
    if end_date:
        end_dt = date.fromisoformat(end_date)
        query = query.where(models.Transaction.txn_date <= end_dt)
        count_query = count_query.where(models.Transaction.txn_date <= end_dt)
    if year:
        query = query.where(models.Transaction.year == year)
        count_query = count_query.where(models.Transaction.year == year)
    if month:
        query = query.where(models.Transaction.month == month)
        count_query = count_query.where(models.Transaction.month == month)
    if direction:
        query = query.where(models.Transaction.direction == direction.lower())
        count_query = count_query.where(models.Transaction.direction == direction.lower())
    if category:
        query = query.where(models.Category.name.ilike(f"%{category.strip()}%"))
        count_query = count_query.where(
            models.Transaction.category_id.in_(
                select(models.Category.id).where(models.Category.name.ilike(f"%{category.strip()}%"))
            )
        )
    if merchant:
        query = query.where(models.Transaction.merchant.ilike(f"%{merchant.strip()}%"))
        count_query = count_query.where(models.Transaction.merchant.ilike(f"%{merchant.strip()}%"))
    if search:
        text = f"%{search.strip()}%"
        query = query.where(
            models.Transaction.description_raw.ilike(text)
            | models.Transaction.description_norm.ilike(text)
            | models.Transaction.merchant.ilike(text)
        )
        count_query = count_query.where(
            models.Transaction.description_raw.ilike(text)
            | models.Transaction.description_norm.ilike(text)
            | models.Transaction.merchant.ilike(text)
        )
    if min_amount is not None:
        query = query.where(models.Transaction.amount >= min_amount)
        count_query = count_query.where(models.Transaction.amount >= min_amount)
    if max_amount is not None:
        query = query.where(models.Transaction.amount <= max_amount)
        count_query = count_query.where(models.Transaction.amount <= max_amount)

    total = int(db.scalar(count_query) or 0)
    rows = db.execute(
        query.order_by(models.Transaction.txn_date.desc(), models.Transaction.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    items = [
        TransactionOut(
            id=tx.id,
            user_id=tx.user_id,
            txn_date=tx.txn_date,
            posted_at=tx.posted_at,
            year=tx.year,
            month=tx.month,
            amount=float(tx.amount or 0),
            signed_amount=float(tx.signed_amount or 0),
            direction=tx.direction,
            currency=tx.currency,
            merchant=tx.merchant,
            category_id=tx.category_id,
            category_name=category_name,
            description_raw=tx.description_raw,
            description_norm=tx.description_norm,
            balance_after=None if tx.balance_after is None else float(tx.balance_after),
            upload_job_id=tx.upload_job_id,
        )
        for tx, category_name in rows
    ]
    return TransactionListOut(items=items, page=page, page_size=page_size, total=total)


@router.get("/{transaction_id}", response_model=TransactionOut)
def get_transaction_detail(
    transaction_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TransactionOut:
    row = db.execute(
        select(models.Transaction, models.Category.name)
        .join(models.Category, models.Transaction.category_id == models.Category.id, isouter=True)
        .where(models.Transaction.id == transaction_id)
        .where(models.Transaction.user_id == current_user.id)
    ).first()
    if not row:
        raise HTTPException(status_code=404, detail="Transaction not found")
    tx, category_name = row
    return TransactionOut(
        id=tx.id,
        user_id=tx.user_id,
        txn_date=tx.txn_date,
        posted_at=tx.posted_at,
        year=tx.year,
        month=tx.month,
        amount=float(tx.amount or 0),
        signed_amount=float(tx.signed_amount or 0),
        direction=tx.direction,
        currency=tx.currency,
        merchant=tx.merchant,
        category_id=tx.category_id,
        category_name=category_name,
        description_raw=tx.description_raw,
        description_norm=tx.description_norm,
        balance_after=None if tx.balance_after is None else float(tx.balance_after),
        upload_job_id=tx.upload_job_id,
    )


@router.patch("/{transaction_id}")
def update_transaction(
    transaction_id: int,
    payload: TransactionPatchIn,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    tx = db.get(models.Transaction, transaction_id)
    if not tx or tx.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Transaction not found")

    updated: list[str] = []
    if payload.category_id is not None:
        category = db.get(models.Category, payload.category_id)
        if not category:
            raise HTTPException(status_code=404, detail="Category not found")
        tx.category_id = category.id
        updated.append("category_id")
    elif payload.category_name:
        category = get_or_create_category(db, payload.category_name, user_id=current_user.id)
        tx.category_id = category.id
        updated.append("category_name")

    if payload.merchant:
        tx.merchant = payload.merchant.strip()
        updated.append("merchant")

    db.commit()
    return {"id": tx.id, "updated_fields": updated}
