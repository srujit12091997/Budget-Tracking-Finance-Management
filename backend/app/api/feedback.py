from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import models
from app.db.schemas import FeedbackIn, StatusOut
from app.db.session import get_db


router = APIRouter(prefix="/feedback")


@router.post("", response_model=StatusOut)
def create_feedback(payload: FeedbackIn, db: Session = Depends(get_db)) -> StatusOut:
    msg = db.get(models.ChatMessage, payload.message_id)
    session = db.get(models.ChatSession, payload.session_id)
    if not msg or not session or session.user_id != payload.user_id:
        raise HTTPException(status_code=404, detail="Message or session not found")

    row = models.Feedback(
        user_id=payload.user_id,
        session_id=payload.session_id,
        message_id=payload.message_id,
        rating=payload.rating,
        reason=payload.reason,
    )
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Feedback already submitted")

    return StatusOut(status="ok")
