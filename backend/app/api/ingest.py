import json
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.db import models
from app.db.schemas import IngestionJobOut
from app.db.session import get_db
from app.services.auth import get_current_user
from app.services.ingestion import (
    SUPPORTED_UPLOAD_FORMATS,
    create_upload_job,
    detect_upload_format,
    process_uploaded_file_bytes,
)


router = APIRouter(prefix="/ingest")


def _find_sample_csv() -> Path | None:
    # ingest.py -> api -> app -> backend -> repo root
    backend_dir = Path(__file__).resolve().parents[2]
    repo_root = backend_dir.parent
    candidates = [
        repo_root / "data" / "sample_transactions.csv",
        backend_dir / "demo_transactions.csv",
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return None


def _as_job_out(job: models.UploadJob) -> IngestionJobOut:
    return IngestionJobOut(
        job_id=job.id,
        status=job.status,
        file_format=job.file_format,
        rows_total=job.rows_total,
        rows_inserted=job.rows_inserted,
        rows_rejected=job.rows_rejected,
        errors=json.loads(job.errors_json or "[]"),
        created_at=job.created_at,
        updated_at=job.updated_at,
    )


@router.post("/upload", response_model=IngestionJobOut)
async def upload_file(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IngestionJobOut:
    file_format = detect_upload_format(file.filename, file.content_type)
    if file_format not in SUPPORTED_UPLOAD_FORMATS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Supported formats: {', '.join(sorted(SUPPORTED_UPLOAD_FORMATS))}",
        )
    contents = await file.read()
    job = create_upload_job(
        db,
        user_id=current_user.id,
        filename=file.filename or "upload",
        file_format=file_format,
    )
    db.commit()
    background_tasks.add_task(
        process_uploaded_file_bytes,
        job.id,
        current_user.id,
        contents,
        file_format,
    )
    return _as_job_out(job)


@router.post("/csv", response_model=IngestionJobOut)
async def ingest_csv(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IngestionJobOut:
    if not (file.filename or "").lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV uploads are supported on /ingest/csv. Use /ingest/upload for all formats.")
    return await upload_file(background_tasks=background_tasks, file=file, current_user=current_user, db=db)


@router.post("/sample", response_model=IngestionJobOut)
def load_sample_data(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IngestionJobOut:
    """Seed a demo dataset so the app can be explored without uploading a real file."""
    sample_path = _find_sample_csv()
    if sample_path is None:
        raise HTTPException(status_code=404, detail="Sample dataset not found on the server.")

    csv_bytes = sample_path.read_bytes()
    job = create_upload_job(db, user_id=current_user.id, filename=sample_path.name, file_format="csv")
    db.commit()

    # Process synchronously so the response means the data is ready to query.
    process_uploaded_file_bytes(job.id, current_user.id, csv_bytes, "csv")

    db.expire_all()
    fresh = db.get(models.UploadJob, job.id)
    return _as_job_out(fresh or job)


@router.get("/jobs/{job_id}", response_model=IngestionJobOut)
def ingestion_job_status(job_id: str, db: Session = Depends(get_db)) -> IngestionJobOut:
    job = db.get(models.UploadJob, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return _as_job_out(job)
