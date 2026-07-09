import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import models
from app.db.schemas import (
    ChatMessagesOut,
    ChatMessageOut,
    ChatSessionCreateIn,
    ChatSessionOut,
    CopilotAnswerOut,
    CopilotMessageIn,
)
from app.db.session import get_db
from app.services.auth import get_current_user
from app.services.chat_orchestrator import generate_copilot_answer
from app.services.llm_tool_orchestrator import generate_copilot_answer_with_llm, llm_enabled


router = APIRouter(prefix="/chat")


@router.post("/sessions", response_model=ChatSessionOut)
def create_session(
    payload: ChatSessionCreateIn,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatSessionOut:
    row = models.ChatSession(user_id=current_user.id, title=payload.title or "Expense Copilot")
    db.add(row)
    db.commit()
    db.refresh(row)
    return ChatSessionOut(session_id=row.id, created_at=row.created_at)


@router.post("/sessions/{session_id}/messages", response_model=CopilotAnswerOut)
def send_message(
    session_id: int,
    payload: CopilotMessageIn,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CopilotAnswerOut:
    session_row = db.get(models.ChatSession, session_id)
    if not session_row or session_row.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Session not found")

    db.add(
        models.ChatMessage(
            session_id=session_id,
            role="user",
            content=payload.message,
            tool_calls_json="[]",
            citations_json="[]",
            chart_json="{}",
        )
    )

    context = {
        "start_date": payload.start_date,
        "end_date": payload.end_date,
        "category": payload.category,
        "merchant": payload.merchant,
        "month": payload.month,
        "year": payload.year,
    }
    result = None
    if llm_enabled():
        result = generate_copilot_answer_with_llm(
            db,
            user_id=current_user.id,
            message=payload.message,
            context=context,
        )
    if result is None:
        result = generate_copilot_answer(
            db,
            user_id=current_user.id,
            message=payload.message,
            context=context,
        )
    db.add(
        models.ChatMessage(
            session_id=session_id,
            role="assistant",
            content=result["answer"],
            tool_calls_json=json.dumps(result.get("tool_trace", [])),
            citations_json=json.dumps(result.get("citations", [])),
            chart_json=json.dumps(result.get("chart") or {}),
        )
    )
    db.commit()

    return CopilotAnswerOut(
        answer=result["answer"],
        metrics=result.get("metrics", {}),
        citations=result.get("citations", []),
        evidence=result.get("evidence", []),
        chart=result.get("chart"),
        tool_trace=result.get("tool_trace", []),
    )


@router.get("/sessions/{session_id}/messages", response_model=ChatMessagesOut)
def get_messages(
    session_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatMessagesOut:
    session_row = db.get(models.ChatSession, session_id)
    if not session_row or session_row.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Session not found")

    rows = db.scalars(
        select(models.ChatMessage)
        .where(models.ChatMessage.session_id == session_id)
        .order_by(models.ChatMessage.created_at.asc())
    ).all()
    messages = [
        ChatMessageOut(
            id=row.id,
            role=row.role,
            content=row.content,
            tool_calls=json.loads(row.tool_calls_json or "[]"),
            citations=json.loads(row.citations_json or "[]"),
            chart=json.loads(row.chart_json or "{}"),
            created_at=row.created_at,
        )
        for row in rows
    ]
    return ChatMessagesOut(messages=messages)
