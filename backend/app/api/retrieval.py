from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import models
from app.db.schemas import RetrievalDebugIn, RetrievalDebugItem, RetrievalDebugOut
from app.db.session import get_db
from app.services.auth import get_current_user
from app.services.retrieval import search_embeddings


router = APIRouter(prefix="/retrieval")


@router.post("/debug", response_model=RetrievalDebugOut)
def retrieval_debug(
    payload: RetrievalDebugIn,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RetrievalDebugOut:
    if payload.rerank_k > payload.top_k:
        raise HTTPException(status_code=400, detail="rerank_k cannot be greater than top_k")

    metadata_filters = {
        "start_date": payload.start_date,
        "end_date": payload.end_date,
        "merchant": payload.merchant,
        "category": payload.category,
    }
    rows = search_embeddings(
        db,
        user_id=current_user.id,
        query=payload.query,
        top_k=payload.top_k,
        rerank_k=payload.rerank_k,
        metadata_filters=metadata_filters,
    )

    results = [
        RetrievalDebugItem(
            rank=idx,
            source_type=row.source_type,
            source_id=row.source_id,
            score=round(row.score, 6),
            chunk_text=row.chunk_text,
            transaction_ids=row.transaction_ids,
        )
        for idx, row in enumerate(rows, start=1)
    ]
    return RetrievalDebugOut(results=results, top_k=payload.top_k, rerank_k=payload.rerank_k)
