import re
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import models
from app.core.time import utcnow


SYSTEM_CATEGORIES = [
    "Housing",
    "Groceries",
    "Food",
    "Transport",
    "Utilities",
    "Subscriptions",
    "Healthcare",
    "Shopping",
    "Travel",
    "Entertainment",
    "Insurance",
    "Income",
    "Transfers",
    "Other",
]


def ensure_user(session: Session, user_id: int) -> models.User:
    user = session.get(models.User, user_id)
    if user:
        return user
    user = models.User(id=user_id, email=f"user{user_id}@local.dev", full_name=f"User {user_id}")
    session.add(user)
    session.flush()
    return user


def ensure_system_categories(session: Session) -> None:
    existing = {
        (row.user_id, row.name.lower())
        for row in session.scalars(select(models.Category)).all()
    }
    for name in SYSTEM_CATEGORIES:
        key = (None, name.lower())
        if key not in existing:
            session.add(models.Category(user_id=None, name=name, parent_name=None, is_system=True))
    session.flush()


def normalize_merchant(name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9 ]+", " ", (name or "").strip().lower())
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned.title() if cleaned else "Unknown"


def normalize_text(text: str) -> str:
    compact = re.sub(r"\s+", " ", (text or "").strip().lower())
    return compact


def parse_date(raw: str) -> datetime:
    raw = (raw or "").strip()
    for fmt in (
        "%Y-%m-%d",
        "%m/%d/%Y",
        "%Y/%m/%d",
        "%d-%m-%Y",
        "%d/%m/%Y",
        "%m-%d-%Y",
        "%Y-%m-%d %H:%M:%S",
        "%m/%d/%Y %H:%M:%S",
    ):
        try:
            return datetime.strptime(raw, fmt)
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(raw)
    except ValueError:
        return utcnow()


def infer_category(description: str, merchant: str, direction: str) -> str:
    text = normalize_text(f"{description} {merchant}")
    if direction == "credit":
        return "Income"
    rules = [
        ("Groceries", ["grocery", "market", "supermarket", "aldi", "costco", "walmart"]),
        ("Food", ["restaurant", "cafe", "coffee", "pizza", "uber eats", "doordash"]),
        ("Transport", ["uber", "lyft", "fuel", "gas", "metro", "transit", "parking"]),
        ("Utilities", ["electric", "water", "utility", "internet", "phone"]),
        ("Subscriptions", ["netflix", "spotify", "subscription", "prime", "youtube"]),
        ("Travel", ["airline", "hotel", "booking", "travel"]),
        ("Healthcare", ["pharmacy", "doctor", "clinic", "hospital"]),
        ("Shopping", ["amazon", "store", "shopping", "mall", "target"]),
        ("Insurance", ["insurance", "premium"]),
        ("Entertainment", ["movie", "cinema", "game", "event"]),
        ("Housing", ["rent", "mortgage", "hoa"]),
    ]
    for category, keywords in rules:
        if any(keyword in text for keyword in keywords):
            return category
    return "Other"


def get_or_create_category(session: Session, name: str, user_id: int | None = None) -> models.Category:
    normalized = (name or "Other").strip().title()
    category = session.scalar(
        select(models.Category)
        .where(models.Category.name == normalized)
        .where(models.Category.user_id.is_(user_id) if user_id is None else models.Category.user_id == user_id)
    )
    if category:
        return category
    if user_id is not None:
        category = session.scalar(
            select(models.Category)
            .where(models.Category.name == normalized)
            .where(models.Category.user_id.is_(None))
        )
        if category:
            return category
    category = models.Category(user_id=user_id, name=normalized, is_system=False, parent_name=None)
    session.add(category)
    session.flush()
    return category
