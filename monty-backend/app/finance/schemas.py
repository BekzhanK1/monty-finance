from datetime import date, datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field

class UserBase(BaseModel):
    telegram_id: int
    first_name: str

class UserCreate(UserBase):
    pass

class UserResponse(UserBase):
    id: int
    is_active: bool

    class Config:
        from_attributes = True

class CategoryBase(BaseModel):
    name: str
    group: str
    type: str
    icon: str

class CategoryResponse(CategoryBase):
    id: int

    class Config:
        from_attributes = True

class MonthlyBudgetBase(BaseModel):
    category_id: int
    period: date
    limit_amount: int

class MonthlyBudgetResponse(MonthlyBudgetBase):
    id: int

    class Config:
        from_attributes = True

class TransactionBase(BaseModel):
    category_id: int
    amount: int
    comment: Optional[str] = None

class TransactionCreate(TransactionBase):
    # Local calendar date (Asia/Almaty); omitted or today means "now".
    transaction_date: Optional[date] = None
    source: Literal["manual", "voice"] = "manual"
    raw_text: Optional[str] = Field(default=None, max_length=500)


class TransactionBulkCreate(BaseModel):
    items: list[TransactionCreate] = Field(min_length=1, max_length=20)


class TransactionUpdate(BaseModel):
    category_id: Optional[int] = None
    amount: Optional[int] = None
    comment: Optional[str] = None


class TransactionResponse(TransactionBase):
    id: str
    user_id: int
    transaction_date: datetime
    source: str = "manual"
    raw_text: Optional[str] = None

    class Config:
        from_attributes = True

class BudgetWithSpent(BaseModel):
    category_id: int
    category_name: str
    category_icon: str
    group: str
    limit_amount: int
    spent: int
    remaining: int

class DashboardResponse(BaseModel):
    total_savings_goal: int
    current_savings: int
    budgets: list[BudgetWithSpent]
    period_start: Optional[date] = None
    period_end: Optional[date] = None
    # Today's (local day) spending in budgeted BASE/COMFORT categories — fixes the daily limit.
    spent_today: int = 0
    # The oldest end date among recently uploaded statements: later card spending is not known yet.
    statements_until: Optional[date] = None


class CategoryCreate(BaseModel):
    name: str
    group: str
    type: str
    icon: str

class CategoryUpdate(BaseModel):
    name: Optional[str] = None
    group: Optional[str] = None
    type: Optional[str] = None
    icon: Optional[str] = None


class SiriExpenseRequest(BaseModel):
    user_id: int
    raw_text: str = Field(min_length=1)


class SiriExpenseResponse(BaseModel):
    message: str


class VoiceDraft(BaseModel):
    amount: int
    category_id: int
    category_name: str
    category_icon: str
    type: str
    comment: str
    transaction_date: Optional[date] = None


class VoiceParseResponse(BaseModel):
    text: str
    drafts: list[VoiceDraft]


StatementBank = Literal["kaspi", "freedom"]


class StatementItemKey(BaseModel):
    op_date: date
    amount: int  # signed, in tiyn
    kind: str = Field(max_length=64)
    details: str = Field(max_length=255)
    ordinal: int = Field(ge=1)


class StatementDraft(StatementItemKey):
    """`category_id` is a suggestion; neither it nor `skipped` set means the person has to decide."""
    category_id: Optional[int] = None
    skipped: bool = False
    note: Optional[str] = None
    # Must be seen by a person: undecided, guessed by the LLM, a refund or a possible duplicate.
    review: bool = False
    # The person's own name for this counterparty, taken from the last operation they renamed.
    comment: Optional[str] = None
    # A transaction typed in by hand that looks like this very operation.
    duplicate_of: Optional[str] = None


class StatementParseResponse(BaseModel):
    bank: StatementBank
    account: str
    since: date
    covered_until: date
    already_imported: int
    items: list[StatementDraft]


class PendingStatementResponse(BaseModel):
    bank: StatementBank
    covered_until: date
    telegram_file_id: str

    class Config:
        from_attributes = True


class StatementImportItem(StatementItemKey):
    # None = not an expense: remembered, but no transaction is created.
    category_id: Optional[int] = None
    comment: Optional[str] = Field(default=None, max_length=255)
    # Whole tenge to record when only a part of the payment is ours; `amount` stays as the bank printed it,
    # because that is how the operation is recognised in the next statement.
    share: Optional[int] = Field(default=None, ge=1)
    # Set when the operation is not recorded because this transaction already is it.
    duplicate_of: Optional[str] = Field(default=None, max_length=36)


class StatementImportRequest(BaseModel):
    bank: StatementBank
    account: str = Field(min_length=1, max_length=8)
    covered_until: date
    items: list[StatementImportItem] = Field(min_length=1, max_length=3000)


class StatementImportResponse(BaseModel):
    saved: int
    skipped: int
