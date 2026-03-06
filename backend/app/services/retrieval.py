import json
from dataclasses import dataclass
from datetime import date

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db import models
from app.services.chunking import build_chunks
from app.services.embedding import cosine_similarity, embed_text
from app.core.time import utc_today


@dataclass
class RetrievalResult:
    source_type: str
    source_id: str
    score: float
    chunk_text: str
    transaction_ids: list[int]


def refresh_embeddings_for_user(session: Session, user_id: int) -> int:
    transactions = session.scalars(
        select(models.Transaction)
        .where(models.Transaction.user_id == user_id)
        .order_by(models.Transaction.txn_date.asc(), models.Transaction.id.asc())
    ).all()
    monthly_rows = session.scalars(
        select(models.MonthlySummary)
        .where(models.MonthlySummary.user_id == user_id)
        .order_by(models.MonthlySummary.year.asc(), models.MonthlySummary.month.asc())
    ).all()
    category_names = {
        row.id: row.name
        for row in session.scalars(select(models.Category)).all()
    }
    chunks = build_chunks(transactions, category_names=category_names, monthly_rows=monthly_rows)

    session.execute(delete(models.TransactionEmbedding).where(models.TransactionEmbedding.user_id == user_id))
    for chunk in chunks:
        session.add(
            models.TransactionEmbedding(
                user_id=user_id,
                transaction_id=chunk.transaction_id,
                source_type=chunk.source_type,
                source_id=chunk.source_id,
                chunk_text=chunk.chunk_text,
                embedding_json=json.dumps(embed_text(chunk.chunk_text)),
                metadata_json=json.dumps(chunk.metadata),
            )
        )
    session.flush()
    return len(chunks)


def refresh_embeddings(session: Session, user_id: int, chunks: list) -> int:
    # Backward-compatible wrapper for older call sites.
    return refresh_embeddings_for_user(session, user_id=user_id)


def _as_date(raw: str | None) -> date | None:
    if not raw:
        return None
    return date.fromisoformat(raw)


def _passes_filters(meta: dict, filters: dict) -> bool:
    if not filters:
        return True
    row_date = None
    if meta.get("date"):
        try:
            row_date = date.fromisoformat(str(meta["date"])[:10])
        except ValueError:
            row_date = None

    start_date = _as_date(filters.get("start_date"))
    end_date = _as_date(filters.get("end_date"))
    if row_date and start_date and row_date < start_date:
        return False
    if row_date and end_date and row_date > end_date:
        return False

    merchant_filter = (filters.get("merchant") or "").strip().lower()
    if merchant_filter:
        merchant = str(meta.get("merchant") or "").lower()
        if merchant_filter not in merchant:
            return False

    category_filter = (filters.get("category") or "").strip().lower()
    if category_filter:
        category = str(meta.get("category") or "").lower()
        if category_filter not in category:
            return False

    return True


def _lexical_score(query: str, text: str) -> float:
    query_terms = {token for token in query.lower().split() if len(token) > 2}
    if not query_terms:
        return 0.0
    text_terms = {token for token in text.lower().split() if len(token) > 2}
    overlap = len(query_terms & text_terms)
    return overlap / max(len(query_terms), 1)


def _recency_score(meta: dict) -> float:
    raw = meta.get("date")
    if not raw:
        return 0.0
    try:
        row_date = date.fromisoformat(str(raw)[:10])
    except ValueError:
        return 0.0
    days_ago = max((utc_today() - row_date).days, 0)
    return 1 / (1 + days_ago / 30)


def search_embeddings(
    session: Session,
    user_id: int,
    query: str,
    top_k: int = 20,
    rerank_k: int = 8,
    metadata_filters: dict | None = None,
) -> list[RetrievalResult]:
    q_vec = embed_text(query)
    candidates = session.scalars(
        select(models.TransactionEmbedding).where(models.TransactionEmbedding.user_id == user_id)
    ).all()

    scored: list[RetrievalResult] = []
    for row in candidates:
        meta = json.loads(row.metadata_json or "{}")
        if not _passes_filters(meta, metadata_filters or {}):
            continue
        embedding = json.loads(row.embedding_json or "[]")
        vector_score = cosine_similarity(q_vec, embedding)
        lexical = _lexical_score(query, row.chunk_text)
        recency = _recency_score(meta)
        score = (0.55 * vector_score) + (0.35 * lexical) + (0.10 * recency)
        scored.append(
            RetrievalResult(
                source_type=row.source_type,
                source_id=row.source_id,
                score=score,
                chunk_text=row.chunk_text,
                transaction_ids=meta.get("transaction_ids", []),
            )
        )

    scored.sort(key=lambda item: item.score, reverse=True)
    top = scored[:top_k]
    if any(term in query.lower() for term in {"highest", "month", "trend"}):
        top.sort(key=lambda item: (item.source_type != "monthly_summary", -item.score))
    return top[:rerank_k]
