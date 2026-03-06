from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.append(str(BACKEND_DIR))

from app.db.init_db import init_db
from app.db.session import SessionLocal
from app.services.ingestion import create_ingestion_job, process_csv_bytes


def main() -> None:
    init_db()
    data_path = Path(__file__).resolve().parents[2] / "data" / "sample_transactions.csv"
    csv_bytes = data_path.read_bytes()

    session = SessionLocal()
    try:
        job = create_ingestion_job(session, user_id=1)
        session.commit()
        job_id = job.id
    finally:
        session.close()

    process_csv_bytes(job_id, 1, csv_bytes)
    print(f"Loaded sample data for user 1. job_id={job_id}")


if __name__ == "__main__":
    main()
