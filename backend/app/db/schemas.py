from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, Field


class IngestionJobOut(BaseModel):
    job_id: str
    status: str
    file_format: str
    rows_total: int = 0
    rows_inserted: int = 0
    rows_rejected: int = 0
    errors: list[str] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class CategoryOut(BaseModel):
    id: int
    name: str
    parent_name: str | None = None
    is_system: bool


class CategoryListOut(BaseModel):
    items: list[CategoryOut]


class TransactionOut(BaseModel):
    id: int
    user_id: int
    txn_date: date
    posted_at: datetime
    year: int
    month: int
    amount: float
    signed_amount: float
    direction: str
    currency: str
    merchant: str | None
    category_id: int | None
    category_name: str | None = None
    description_raw: str
    description_norm: str
    balance_after: float | None
    upload_job_id: str | None = None


class TransactionListOut(BaseModel):
    items: list[TransactionOut]
    page: int
    page_size: int
    total: int


class TransactionPatchIn(BaseModel):
    category_id: int | None = None
    category_name: str | None = None
    merchant: str | None = None


class BalanceSummaryOut(BaseModel):
    year: int
    month: int
    opening_balance: float | None
    total_credits: float
    total_debits: float
    closing_balance: float | None
    transaction_count: int
    is_balance_estimated: bool


class MonthlyBalanceSeriesItem(BaseModel):
    month: str
    opening_balance: float | None
    total_credits: float
    total_debits: float
    closing_balance: float | None


class CategoryTotalItem(BaseModel):
    category: str
    total: float
    tx_count: int
    pct_of_debits: float


class CategoryTotalsOut(BaseModel):
    items: list[CategoryTotalItem]


class IncomeExpenseItem(BaseModel):
    month: str
    total_credits: float
    total_debits: float


class IncomeExpenseOut(BaseModel):
    items: list[IncomeExpenseItem]


class DailyTrendItem(BaseModel):
    date: str
    total_debits: float
    total_credits: float


class DailyTrendOut(BaseModel):
    items: list[DailyTrendItem]


class MonthlyBalanceSeriesOut(BaseModel):
    items: list[MonthlyBalanceSeriesItem]


class DashboardOverviewOut(BaseModel):
    period: dict[str, str]
    totals: dict[str, float | int | None]
    monthly_balance_series: list[MonthlyBalanceSeriesItem]
    category_breakdown: list[CategoryTotalItem]
    income_vs_expense: list[IncomeExpenseItem]
    daily_trend: list[DailyTrendItem]


class ChartSeriesPoint(BaseModel):
    x: str
    y: float
    label: str | None = None


class ChartSeries(BaseModel):
    name: str
    points: list[ChartSeriesPoint]


class ChartSpec(BaseModel):
    chart_type: str
    title: str
    x_label: str
    y_label: str
    series: list[ChartSeries]


class CopilotEvidenceItem(BaseModel):
    transaction_id: int
    date: str
    amount: float
    direction: str
    merchant: str | None
    category: str | None
    description: str


class TokenRequestIn(BaseModel):
    email: str
    full_name: str | None = None


class TokenOut(BaseModel):
    token: str
    token_type: str = "bearer"
    user_id: int
    email: str


class MeOut(BaseModel):
    user_id: int
    email: str
    full_name: str | None = None


class CopilotMessageIn(BaseModel):
    message: str
    start_date: str | None = None
    end_date: str | None = None
    category: str | None = None
    merchant: str | None = None
    month: str | None = None
    year: int | None = None


class CopilotAnswerOut(BaseModel):
    answer: str
    metrics: dict[str, float | int | str | None]
    citations: list[int]
    evidence: list[CopilotEvidenceItem]
    chart: ChartSpec | None
    tool_trace: list[dict[str, Any]]


class ChatSessionCreateIn(BaseModel):
    title: str | None = None


class ChatSessionOut(BaseModel):
    session_id: int
    created_at: datetime


class ChatMessageOut(BaseModel):
    id: int
    role: str
    content: str
    tool_calls: list[dict[str, Any]]
    citations: list[int]
    chart: dict[str, Any] | None = None
    created_at: datetime


class ChatMessagesOut(BaseModel):
    messages: list[ChatMessageOut]


class FeedbackIn(BaseModel):
    session_id: int
    message_id: int
    rating: int
    reason: str | None = None


class StatusOut(BaseModel):
    status: str


class HealthOut(BaseModel):
    status: str
    version: str
    env: str
    db: str | None = None


class RetrievalDebugIn(BaseModel):
    query: str
    top_k: int = 20
    rerank_k: int = 8
    start_date: str | None = None
    end_date: str | None = None
    merchant: str | None = None
    category: str | None = None


class RetrievalDebugItem(BaseModel):
    rank: int
    source_type: str
    source_id: str
    score: float
    chunk_text: str
    transaction_ids: list[int]


class RetrievalDebugOut(BaseModel):
    results: list[RetrievalDebugItem]
    top_k: int
    rerank_k: int
