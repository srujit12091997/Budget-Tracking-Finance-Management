import json
from dataclasses import dataclass
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.append(str(BACKEND_DIR))

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.db import models
from app.db.init_db import init_db
from app.services.retrieval import search_embeddings


@dataclass
class Metrics:
    p_at_5: float
    r_at_20: float
    mrr: float


def evaluate(dataset_path: str) -> Metrics:
    init_db()
    engine = create_engine(settings.database_url, connect_args={"check_same_thread": False} if settings.database_url.startswith("sqlite") else {})
    Session = sessionmaker(bind=engine)

    with open(dataset_path, "r", encoding="utf-8") as f:
        samples = json.load(f)

    p_scores = []
    r_scores = []
    rr_scores = []

    session = Session()
    try:
        for sample in samples:
            user_id = sample["user_id"]
            query = sample["query"]
            gold = set(sample.get("gold_transaction_ids", []))
            if not gold and sample.get("gold_filters"):
                filters = sample["gold_filters"]
                tx_query = select(models.Transaction.id).where(models.Transaction.user_id == user_id)
                if filters.get("merchant"):
                    merchant_name = filters["merchant"].lower()
                    merchant_ids = [
                        m.id
                        for m in session.scalars(select(models.Merchant)).all()
                        if merchant_name in m.name_raw.lower()
                    ]
                    if merchant_ids:
                        tx_query = tx_query.where(models.Transaction.merchant_id.in_(merchant_ids))
                if filters.get("category"):
                    category_name = filters["category"].lower()
                    category_ids = [
                        c.id
                        for c in session.scalars(select(models.Category)).all()
                        if category_name in c.name.lower()
                    ]
                    if category_ids:
                        tx_query = tx_query.where(models.Transaction.category_id.in_(category_ids))
                gold = set(session.scalars(tx_query).all())

            results = search_embeddings(session, user_id=user_id, query=query, top_k=20, rerank_k=20)
            ranked_ids = []
            for result in results:
                ranked_ids.extend(result.transaction_ids)
            ranked_ids = ranked_ids[:20]

            top5 = ranked_ids[:5]
            hit_top5 = [tx for tx in top5 if tx in gold]
            hit_top20 = [tx for tx in ranked_ids if tx in gold]

            p_scores.append(len(hit_top5) / 5 if top5 else 0.0)
            r_scores.append(len(set(hit_top20)) / max(len(gold), 1))

            rr = 0.0
            for idx, tx_id in enumerate(ranked_ids, start=1):
                if tx_id in gold:
                    rr = 1.0 / idx
                    break
            rr_scores.append(rr)
    finally:
        session.close()

    n = max(len(samples), 1)
    return Metrics(
        p_at_5=sum(p_scores) / n,
        r_at_20=sum(r_scores) / n,
        mrr=sum(rr_scores) / n,
    )


def main() -> None:
    dataset = Path(__file__).resolve().parents[2] / "data" / "eval_queries.json"
    metrics = evaluate(str(dataset))
    print(json.dumps({"precision_at_5": metrics.p_at_5, "recall_at_20": metrics.r_at_20, "mrr": metrics.mrr}, indent=2))


if __name__ == "__main__":
    main()
