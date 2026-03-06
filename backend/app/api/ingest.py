import json

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.db import models
from app.db.schemas import IngestionJobOut
from app.db.session import get_db
from app.services.ingestion import (
    SUPPORTED_UPLOAD_FORMATS,
    create_upload_job,
    detect_upload_format,
    process_uploaded_file_bytes,
)


router = APIRouter(prefix="/ingest")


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
    user_id: int = Form(...),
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
        user_id=user_id,
        filename=file.filename or "upload",
        file_format=file_format,
    )
    db.commit()
    background_tasks.add_task(
        process_uploaded_file_bytes,
        job.id,
        user_id,
        contents,
        file_format,
    )
    return _as_job_out(job)


@router.post("/csv", response_model=IngestionJobOut)
async def ingest_csv(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    user_id: int = Form(...),
    db: Session = Depends(get_db),
) -> IngestionJobOut:
    if not (file.filename or "").lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV uploads are supported on /ingest/csv. Use /ingest/upload for all formats.")
    return await upload_file(background_tasks=background_tasks, file=file, user_id=user_id, db=db)


@router.get("/jobs/{job_id}", response_model=IngestionJobOut)
def ingestion_job_status(job_id: str, db: Session = Depends(get_db)) -> IngestionJobOut:
    job = db.get(models.UploadJob, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return _as_job_out(job)
