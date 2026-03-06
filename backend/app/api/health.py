from fastapi import APIRouter
from sqlalchemy import text

from app.core.config import settings
from app.db.session import SessionLocal
from app.db.schemas import HealthOut


router = APIRouter()


@router.get("/health", response_model=HealthOut)
def health() -> HealthOut:
    db_status = "ok"
    session = SessionLocal()
    try:
        session.execute(text("SELECT 1"))
    except Exception:
        db_status = "error"
    finally:
        session.close()
    service_status = "ok" if db_status == "ok" else "degraded"
    return HealthOut(status=service_status, version="0.1.0", env=settings.env, db=db_status)
