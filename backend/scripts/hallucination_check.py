import json
import re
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


NUMBER_RE = re.compile(r"\$?(\d+(?:\.\d+)?)")


def unsupported_claim_rate(dataset_path: str) -> float:
    init_db()
    engine = create_engine(settings.database_url, connect_args={"check_same_thread": False} if settings.database_url.startswith("sqlite") else {})
    Session = sessionmaker(bind=engine)

    with open(dataset_path, "r", encoding="utf-8") as f:
        rows = json.load(f)

    unsupported = 0
    total_claims = 0
    session = Session()
    try:
        merchant_names = {m.name_raw.lower() for m in session.scalars(select(models.Merchant)).all()}
        transaction_amounts = {round(float(t.amount), 2) for t in session.scalars(select(models.Transaction)).all()}

        for row in rows:
            answer = row.get("answer", "")
            claims = NUMBER_RE.findall(answer)
            total_claims += len(claims)
            for claim in claims:
                value = round(float(claim), 2)
                if value not in transaction_amounts:
                    unsupported += 1

            words = {w.lower() for w in re.split(r"\W+", answer) if len(w) > 3}
            merchant_mentions = {w for w in words if any(w in m for m in merchant_names)}
            total_claims += len(merchant_mentions)
            # Merchant claim counted unsupported only if no merchant contains token.
            for mention in merchant_mentions:
                if not any(mention in name for name in merchant_names):
                    unsupported += 1
    finally:
        session.close()

    return unsupported / max(total_claims, 1)


def main() -> None:
    dataset = Path(__file__).resolve().parents[2] / "data" / "eval_answers.json"
    rate = unsupported_claim_rate(str(dataset))
    print(json.dumps({"unsupported_claim_rate": rate}, indent=2))


if __name__ == "__main__":
    main()
