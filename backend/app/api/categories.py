from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import models
from app.db.schemas import CategoryListOut, CategoryOut
from app.db.session import get_db
from app.services.auth import get_current_user


router = APIRouter(prefix="/categories")


@router.get("", response_model=CategoryListOut)
def list_categories(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CategoryListOut:
    rows = db.scalars(
        select(models.Category)
        .where((models.Category.user_id == current_user.id) | models.Category.user_id.is_(None))
        .order_by(models.Category.name.asc())
    ).all()
    items = [
        CategoryOut(
            id=row.id,
            name=row.name,
            parent_name=row.parent_name,
            is_system=row.is_system,
        )
        for row in rows
    ]
    return CategoryListOut(items=items)
