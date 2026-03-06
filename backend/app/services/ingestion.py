import csv
import hashlib
import io
import json
import re
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import models
from app.db.session import SessionLocal
from app.core.time import utcnow
from app.services.utils import (
    ensure_system_categories,
    ensure_user,
    get_or_create_category,
    infer_category,
    normalize_merchant,
    normalize_text,
    parse_date,
)


SUPPORTED_UPLOAD_FORMATS = {"csv", "xlsx", "pdf"}

FIELD_ALIASES = {
    "date": [
        "date",
        "transaction date",
        "posted date",
        "posted_at",
        "posted date/time",
        "posting date",
        "txn date",
    ],
    "amount": ["amount", "amt", "value", "transaction amount"],
    "credit": ["credit", "deposit", "inflow", "cr"],
    "debit": ["debit", "withdrawal", "outflow", "dr"],
    "direction": ["direction", "type", "dr_cr", "transaction type"],
    "description": ["description", "memo", "narration", "details", "remark", "particulars"],
    "merchant": ["merchant", "payee", "vendor", "counterparty", "name"],
    "category": ["category", "expense category", "type category"],
    "balance": ["balance", "running balance", "balance_after", "closing balance"],
    "currency": ["currency", "ccy"],
    "external_id": ["transaction id", "txn id", "reference", "ref"],
}


def detect_upload_format(filename: str, content_type: str | None = None) -> str:
    name = (filename or "").lower()
    if name.endswith(".csv"):
        return "csv"
    if name.endswith(".xlsx") or name.endswith(".xls"):
        return "xlsx"
    if name.endswith(".pdf"):
        return "pdf"
    if content_type:
        lower = content_type.lower()
        if "csv" in lower:
            return "csv"
        if "spreadsheet" in lower or "excel" in lower:
            return "xlsx"
        if "pdf" in lower:
            return "pdf"
    return "csv"


def create_upload_job(
    session: Session,
    user_id: int,
    filename: str,
    file_format: str,
) -> models.UploadJob:
    ensure_user(session, user_id)
    if file_format not in SUPPORTED_UPLOAD_FORMATS:
        raise ValueError(f"Unsupported file format: {file_format}")
    now = utcnow()
    job = models.UploadJob(
        id=str(uuid.uuid4()),
        user_id=user_id,
        filename=filename or "upload",
        file_format=file_format,
        status="queued",
        rows_total=0,
        rows_inserted=0,
        rows_rejected=0,
        errors_json="[]",
        created_at=now,
        updated_at=now,
    )
    session.add(job)
    session.flush()
    return job


def create_ingestion_job(session: Session, user_id: int) -> models.UploadJob:
    return create_upload_job(session, user_id=user_id, filename="upload.csv", file_format="csv")


def _clean_header(value: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(value or "").strip().lower())


def _read_csv_rows(file_bytes: bytes) -> list[dict[str, Any]]:
    decoded = file_bytes.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(decoded))
    return [dict(row) for row in reader]


def _read_xlsx_rows(file_bytes: bytes) -> list[dict[str, Any]]:
    import openpyxl

    workbook = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True, read_only=True)
    sheet = workbook.active
    rows = list(sheet.iter_rows(values_only=True))
    if not rows:
        return []
    headers = [str(col).strip() if col is not None else "" for col in rows[0]]
    out: list[dict[str, Any]] = []
    for values in rows[1:]:
        if values is None:
            continue
        record = {}
        for idx, header in enumerate(headers):
            if not header:
                continue
            record[header] = values[idx] if idx < len(values) else None
        if any(v not in (None, "", " ") for v in record.values()):
            out.append(record)
    return out


def _extract_pdf_rows(file_bytes: bytes) -> list[dict[str, Any]]:
    import pdfplumber

    rows: list[dict[str, Any]] = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            table = page.extract_table()
            if table and len(table) > 1:
                headers = [str(h or "").strip() for h in table[0]]
                for raw_values in table[1:]:
                    record = {}
                    for idx, header in enumerate(headers):
                        if not header:
                            continue
                        value = raw_values[idx] if idx < len(raw_values) else None
                        record[header] = value
                    if record:
                        rows.append(record)
                continue

            text = page.extract_text() or ""
            line_pattern = re.compile(
                r"(?P<date>\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\s+(?P<description>.+?)\s+(?P<amount>\(?-?\$?[\d,]+(?:\.\d{2})?\)?)\s*$"
            )
            for line in text.splitlines():
                match = line_pattern.search(line.strip())
                if not match:
                    continue
                rows.append(
                    {
                        "date": match.group("date"),
                        "description": match.group("description"),
                        "amount": match.group("amount"),
                    }
                )
    return rows


def extract_rows_from_upload(file_bytes: bytes, file_format: str) -> list[dict[str, Any]]:
    if file_format == "csv":
        return _read_csv_rows(file_bytes)
    if file_format == "xlsx":
        return _read_xlsx_rows(file_bytes)
    if file_format == "pdf":
        return _extract_pdf_rows(file_bytes)
    raise ValueError(f"Unsupported file format: {file_format}")


def _resolve_field_map(rows: list[dict[str, Any]]) -> dict[str, str | None]:
    if not rows:
        return {field: None for field in FIELD_ALIASES}

    headers = list(rows[0].keys())
    normalized_header_map = {_clean_header(header): header for header in headers}
    field_map: dict[str, str | None] = {}
    for field, aliases in FIELD_ALIASES.items():
        found = None
        for alias in aliases:
            cleaned_alias = _clean_header(alias)
            if cleaned_alias in normalized_header_map:
                found = normalized_header_map[cleaned_alias]
                break
            for key, original in normalized_header_map.items():
                if cleaned_alias and cleaned_alias in key:
                    found = original
                    break
            if found:
                break
        field_map[field] = found
    return field_map


def _parse_amount(raw_value: Any) -> float | None:
    if raw_value is None:
        return None
    if isinstance(raw_value, (int, float)):
        return float(raw_value)
    text = str(raw_value).strip()
    if not text:
        return None

    text = text.replace("USD", "").replace("$", "").replace(",", "").strip()
    is_negative = False
    if text.startswith("(") and text.endswith(")"):
        is_negative = True
        text = text[1:-1]
    if text.endswith("CR"):
        text = text[:-2]
    if text.endswith("DR"):
        is_negative = True
        text = text[:-2]
    text = text.strip()
    if not text:
        return None
    try:
        value = float(text)
    except ValueError:
        return None
    if is_negative:
        value = -abs(value)
    return value


def _resolve_amount_and_direction(
    amount_value: Any,
    credit_value: Any,
    debit_value: Any,
    direction_value: Any,
    description: str,
) -> tuple[float | None, str | None]:
    credit = _parse_amount(credit_value)
    debit = _parse_amount(debit_value)
    amount = _parse_amount(amount_value)
    direction_text = str(direction_value or "").strip().lower()

    if credit not in (None, 0):
        return abs(credit), "credit"
    if debit not in (None, 0):
        return abs(debit), "debit"
    if amount is None:
        return None, None

    if direction_text in {"credit", "cr", "income", "inflow", "deposit"}:
        return abs(amount), "credit"
    if direction_text in {"debit", "dr", "expense", "outflow", "withdrawal"}:
        return abs(amount), "debit"

    description_text = normalize_text(description)
    credit_keywords = {"salary", "payroll", "refund", "reimbursement", "interest", "deposit"}
    if any(token in description_text for token in credit_keywords):
        return abs(amount), "credit"
    if amount < 0:
        return abs(amount), "debit"
    return abs(amount), "debit"


def _build_dedupe_hash(
    user_id: int,
    txn_date: datetime,
    amount: float,
    direction: str,
    description_norm: str,
    merchant: str,
) -> str:
    signature = "|".join(
        [
            str(user_id),
            str(txn_date.date()),
            f"{amount:.2f}",
            direction,
            description_norm,
            merchant,
        ]
    )
    return hashlib.sha1(signature.encode("utf-8")).hexdigest()


def _normalize_transaction_rows(
    user_id: int,
    file_format: str,
    rows: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[str]]:
    field_map = _resolve_field_map(rows)
    normalized: list[dict[str, Any]] = []
    errors: list[str] = []

    for row_idx, row in enumerate(rows, start=1):
        try:
            raw_date = row.get(field_map["date"]) if field_map["date"] else None
            if raw_date in (None, ""):
                raise ValueError("missing date")
            txn_dt = parse_date(str(raw_date))

            description = (
                str(row.get(field_map["description"]) if field_map["description"] else "")
                or str(row.get(field_map["merchant"]) if field_map["merchant"] else "")
                or "No description"
            ).strip()
            merchant = normalize_merchant(str(row.get(field_map["merchant"]) if field_map["merchant"] else "") or description)
            amount, direction = _resolve_amount_and_direction(
                row.get(field_map["amount"]) if field_map["amount"] else None,
                row.get(field_map["credit"]) if field_map["credit"] else None,
                row.get(field_map["debit"]) if field_map["debit"] else None,
                row.get(field_map["direction"]) if field_map["direction"] else None,
                description=description,
            )
            if amount is None or direction is None:
                raise ValueError("missing amount")

            category_raw = str(row.get(field_map["category"]) if field_map["category"] else "").strip()
            category_name = category_raw or infer_category(description, merchant, direction)

            currency = str(row.get(field_map["currency"]) if field_map["currency"] else "USD").strip().upper()
            if not currency:
                currency = "USD"
            currency = currency[:3]

            balance_after = _parse_amount(row.get(field_map["balance"]) if field_map["balance"] else None)
            description_norm = normalize_text(description)
            signed_amount = amount if direction == "credit" else -amount

            dedupe_hash = _build_dedupe_hash(
                user_id=user_id,
                txn_date=txn_dt,
                amount=amount,
                direction=direction,
                description_norm=description_norm,
                merchant=merchant,
            )
            normalized.append(
                {
                    "txn_date": txn_dt.date(),
                    "posted_at": txn_dt,
                    "year": txn_dt.year,
                    "month": txn_dt.month,
                    "amount": amount,
                    "signed_amount": signed_amount,
                    "direction": direction,
                    "currency": currency,
                    "description_raw": description,
                    "description_norm": description_norm,
                    "merchant": merchant,
                    "category_name": category_name,
                    "balance_after": balance_after,
                    "external_id": str(row.get(field_map["external_id"])) if field_map["external_id"] else None,
                    "dedupe_hash": dedupe_hash,
                    "metadata_json": json.dumps(
                        {
                            "source_row": row_idx,
                            "source_format": file_format,
                        }
                    ),
                }
            )
        except Exception as exc:  # pragma: no cover - defensive row parser
            errors.append(f"row {row_idx}: {exc}")
    return normalized, errors


def process_uploaded_file_bytes(
    job_id: str,
    user_id: int,
    file_bytes: bytes,
    file_format: str,
) -> None:
    session = SessionLocal()
    try:
        job = session.get(models.UploadJob, job_id)
        if not job:
            return
        job.status = "running"
        job.updated_at = utcnow()
        session.commit()

        ensure_user(session, user_id)
        ensure_system_categories(session)

        extracted_rows = extract_rows_from_upload(file_bytes, file_format=file_format)
        normalized_rows, parse_errors = _normalize_transaction_rows(user_id=user_id, file_format=file_format, rows=extracted_rows)

        existing_hashes = {
            row[0]
            for row in session.execute(
                select(models.Transaction.dedupe_hash).where(models.Transaction.user_id == user_id)
            ).all()
        }

        inserted = 0
        rejected_messages = list(parse_errors)
        affected_periods: set[tuple[int, int]] = set()

        for idx, row in enumerate(normalized_rows, start=1):
            if row["dedupe_hash"] in existing_hashes:
                rejected_messages.append(f"row {idx}: duplicate transaction")
                continue
            category = get_or_create_category(session, row["category_name"], user_id=user_id)
            tx = models.Transaction(
                user_id=user_id,
                upload_job_id=job_id,
                external_id=row["external_id"],
                account_ref=None,
                txn_date=row["txn_date"],
                posted_at=row["posted_at"],
                year=row["year"],
                month=row["month"],
                direction=row["direction"],
                amount=row["amount"],
                signed_amount=row["signed_amount"],
                currency=row["currency"],
                description_raw=row["description_raw"],
                description_norm=row["description_norm"],
                merchant=row["merchant"],
                category_id=category.id,
                balance_after=row["balance_after"],
                dedupe_hash=row["dedupe_hash"],
                metadata_json=row["metadata_json"],
            )
            session.add(tx)
            existing_hashes.add(row["dedupe_hash"])
            inserted += 1
            affected_periods.add((row["year"], row["month"]))

        session.flush()

        if affected_periods:
            from app.services.insights import refresh_monthly_summaries
            from app.services.retrieval import refresh_embeddings_for_user

            refresh_monthly_summaries(session, user_id=user_id, periods=affected_periods)
            refresh_embeddings_for_user(session, user_id=user_id)

        job.status = "completed" if not rejected_messages else "completed_with_errors"
        job.rows_total = len(extracted_rows)
        job.rows_inserted = inserted
        job.rows_rejected = len(rejected_messages)
        job.errors_json = json.dumps(rejected_messages[:200])
        job.updated_at = utcnow()
        session.commit()
    except Exception as exc:  # pragma: no cover - safeguard for async worker path
        job = session.get(models.UploadJob, job_id)
        if job:
            job.status = "failed"
            job.errors_json = json.dumps([str(exc)])
            job.updated_at = utcnow()
            session.commit()
    finally:
        session.close()


def process_csv_bytes(job_id: str, user_id: int, csv_bytes: bytes) -> None:
    process_uploaded_file_bytes(
        job_id=job_id,
        user_id=user_id,
        file_bytes=csv_bytes,
        file_format="csv",
    )
