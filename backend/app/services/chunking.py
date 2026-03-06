from dataclasses import dataclass

from app.db import models


@dataclass
class ChunkRecord:
    source_type: str
    source_id: str
    chunk_text: str
    metadata: dict
    transaction_id: int | None = None


def _tx_chunk_text(tx: models.Transaction, category_name: str) -> str:
    return (
        f"transaction_id={tx.id} | date={tx.txn_date} | merchant={tx.merchant or 'Unknown'} "
        f"| category={category_name} | direction={tx.direction} | amount={float(tx.amount):.2f} "
        f"| signed_amount={float(tx.signed_amount):.2f} | description={tx.description_norm}"
    )


def build_transaction_chunks(
    transactions: list[models.Transaction],
    category_names: dict[int, str],
) -> list[ChunkRecord]:
    chunks: list[ChunkRecord] = []
    for tx in transactions:
        category_name = category_names.get(tx.category_id or -1, "Other")
        chunks.append(
            ChunkRecord(
                source_type="transaction",
                source_id=str(tx.id),
                chunk_text=_tx_chunk_text(tx, category_name),
                metadata={
                    "transaction_ids": [tx.id],
                    "transaction_id": tx.id,
                    "date": str(tx.txn_date),
                    "year": tx.year,
                    "month": tx.month,
                    "merchant": tx.merchant,
                    "category": category_name,
                    "direction": tx.direction,
                    "amount": float(tx.amount),
                },
                transaction_id=tx.id,
            )
        )
    return chunks


def build_monthly_summary_chunks(
    monthly_rows: list[models.MonthlySummary],
) -> list[ChunkRecord]:
    chunks: list[ChunkRecord] = []
    for row in monthly_rows:
        text = (
            f"monthly_summary | month={row.year:04d}-{row.month:02d} "
            f"| opening_balance={'' if row.opening_balance is None else f'{float(row.opening_balance):.2f}'} "
            f"| credits={float(row.total_credits or 0):.2f} "
            f"| debits={float(row.total_debits or 0):.2f} "
            f"| closing_balance={'' if row.closing_balance is None else f'{float(row.closing_balance):.2f}'} "
            f"| tx_count={row.transaction_count}"
        )
        chunks.append(
            ChunkRecord(
                source_type="monthly_summary",
                source_id=f"{row.year:04d}-{row.month:02d}",
                chunk_text=text,
                metadata={
                    "year": row.year,
                    "month": row.month,
                    "date": f"{row.year:04d}-{row.month:02d}-01",
                    "total_debits": float(row.total_debits or 0),
                    "total_credits": float(row.total_credits or 0),
                    "transaction_ids": [],
                },
            )
        )
    return chunks


def build_chunks(
    transactions: list[models.Transaction],
    category_names: dict[int, str],
    monthly_rows: list[models.MonthlySummary],
) -> list[ChunkRecord]:
    chunks = []
    chunks.extend(build_transaction_chunks(transactions, category_names))
    chunks.extend(build_monthly_summary_chunks(monthly_rows))
    return chunks
