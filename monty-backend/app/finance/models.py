import uuid
from datetime import datetime
from sqlalchemy import Column, Index, Integer, String, BigInteger, Boolean, ForeignKey, DateTime, Date, Enum as SQLEnum, UniqueConstraint, event, false
from sqlalchemy.orm import Session, relationship, with_loader_criteria
from app.core.config import Base
from app.core.household import MVP_HOUSEHOLD_ID
import enum

class CategoryGroup(str, enum.Enum):
    BASE = "BASE"
    COMFORT = "COMFORT"
    SAVINGS = "SAVINGS"
    INCOME = "INCOME"

class TransactionType(str, enum.Enum):
    EXPENSE = "EXPENSE"
    INCOME = "INCOME"

class TransactionSource(str, enum.Enum):
    MANUAL = "manual"
    VOICE = "voice"
    SIRI = "siri"
    BOT = "bot"
    STATEMENT = "statement"

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    telegram_id = Column(BigInteger, unique=True, index=True, nullable=False)
    first_name = Column(String(100), nullable=False)
    is_active = Column(Boolean, default=True)
    household_id = Column(Integer, nullable=False, default=1, index=True)

    transactions = relationship("Transaction", back_populates="user")

class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), nullable=False)
    group = Column(SQLEnum(CategoryGroup), nullable=False)
    type = Column(SQLEnum(TransactionType), nullable=False)
    icon = Column(String(10), nullable=False)

    transactions = relationship("Transaction", back_populates="category")
    budgets = relationship("MonthlyBudget", back_populates="category")

class MonthlyBudget(Base):
    __tablename__ = "monthly_budgets"
    # A row is the limit in force from `period` on (see services/budget_limits.py).
    __table_args__ = (Index("ix_monthly_budgets_category_period", "category_id", "period"),)

    id = Column(Integer, primary_key=True, index=True)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    period = Column(Date, nullable=False)
    limit_amount = Column(Integer, nullable=False)

    category = relationship("Category", back_populates="budgets")

class SalaryDayChange(Base):
    """From `starts_on` periods begin on `salary_day`; set on `changed_on` (see services/salary_schedule.py).

    Rows are history: a change never edits an earlier row, so past periods keep their boundaries.
    """

    __tablename__ = "finance_salary_day_changes"

    id = Column(Integer, primary_key=True)
    # Finance is single-household until M-05; salary_schedule reads MVP_HOUSEHOLD_ID only.
    household_id = Column(Integer, nullable=False, default=MVP_HOUSEHOLD_ID, server_default=str(MVP_HOUSEHOLD_ID), index=True)
    changed_on = Column(Date, nullable=False)
    starts_on = Column(Date, nullable=False, index=True)
    salary_day = Column(Integer, nullable=False)


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    amount = Column(Integer, nullable=False)
    transaction_date = Column(DateTime, default=datetime.utcnow)
    comment = Column(String(255), nullable=True)
    # Stored as plain strings (TransactionSource values) so new sources need no enum migration.
    source = Column(String(16), nullable=False, default=TransactionSource.MANUAL.value, server_default=TransactionSource.MANUAL.value)
    raw_text = Column(String(500), nullable=True)
    # Hidden expenses are invisible to everyone (lists, budgets, analytics, digests) until
    # their author reveals them; only the /transactions/hidden endpoints can see them.
    is_hidden = Column(Boolean, nullable=False, default=False, server_default=false())

    user = relationship("User", back_populates="transactions")
    category = relationship("Category", back_populates="transactions")


class StatementOperation(Base):
    """A bank statement line that was already reviewed, including the ones that are not an expense.

    Banks give no operation id, and two equal coffees on one day are two real operations. So `ordinal`
    numbers equal lines within a day (1, 2, …): the same line in the next, overlapping statement gets
    the same number and is recognised, while a third coffee gets a new one.
    """

    __tablename__ = "statement_operations"
    __table_args__ = (
        UniqueConstraint("bank", "account", "op_date", "amount", "kind", "details", "ordinal", name="uq_statement_operation"),
    )

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    bank = Column(String(16), nullable=False)
    account = Column(String(8), nullable=False)
    op_date = Column(Date, nullable=False)
    amount = Column(BigInteger, nullable=False)  # signed, in tiyn
    kind = Column(String(64), nullable=False)
    details = Column(String(255), nullable=False, index=True)
    ordinal = Column(Integer, nullable=False)
    # "Not an expense" chosen in the review; kept so the line never comes back.
    skipped = Column(Boolean, nullable=False)
    # Deleting the transaction keeps this row, so a deleted expense is not imported again.
    transaction_id = Column(String(36), ForeignKey("transactions.id", ondelete="SET NULL"), nullable=True)


class StatementAccount(Base):
    """How far a bank account is covered by statements, and who uploaded the last one (they get the reminders)."""

    __tablename__ = "statement_accounts"
    __table_args__ = (UniqueConstraint("user_id", "bank", "account", name="uq_statement_account"),)

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    bank = Column(String(16), nullable=False)
    account = Column(String(8), nullable=False)
    covered_until = Column(Date, nullable=False)


class PendingStatement(Base):
    """A PDF shared to the bot and not recorded yet: the app opens it by itself until it is dealt with.

    Only a reference: the file stays in Telegram and is read again by its id, no operations are kept.
    """

    __tablename__ = "pending_statements"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    bank = Column(String(16), nullable=False)
    account = Column(String(8), nullable=False)
    covered_until = Column(Date, nullable=False)
    telegram_file_id = Column(String(255), nullable=False)


# Execution option that lets a statement see hidden transactions.
INCLUDE_HIDDEN = "include_hidden"


@event.listens_for(Session, "do_orm_execute")
def _exclude_hidden_transactions(state):
    """Filter hidden transactions out of every ORM statement unless it opts in with INCLUDE_HIDDEN.

    Global on purpose: a new query (sum, join, export) can't leak a hidden expense by forgetting a filter.
    Column loads (refresh of an object already in hand) are left alone.
    """
    if state.is_column_load or state.execution_options.get(INCLUDE_HIDDEN, False):
        return
    if state.is_select or state.is_update or state.is_delete:
        state.statement = state.statement.options(
            with_loader_criteria(Transaction, Transaction.is_hidden.is_(False), include_aliases=True)
        )

class Settings(Base):
    __tablename__ = "settings"

    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(50), unique=True, nullable=False)
    value = Column(String(255), nullable=False)
