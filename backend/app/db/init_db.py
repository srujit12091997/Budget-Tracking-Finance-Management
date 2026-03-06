from app.db.base import Base
from app.db.session import engine, SessionLocal
from app.services.utils import ensure_system_categories


def init_db() -> None:
    # Keep create_all as a non-destructive bootstrap for local dev and tests.
    # Schema evolution should be managed through Alembic migrations.
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        ensure_system_categories(session)
        session.commit()
    finally:
        session.close()
