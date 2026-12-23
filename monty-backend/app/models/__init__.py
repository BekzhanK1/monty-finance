"""ORM barrel: import every model module so `Base.metadata` includes every table (Alembic env)."""

from app.finance import models as _finance_models  # noqa: F401
from app.mcp_server import models as _mcp_models  # noqa: F401

from app.finance.models import (
    Category,
    CategoryGroup,
    MonthlyBudget,
    SalaryDayChange,
    Settings,
    PendingStatement,
    StatementAccount,
    StatementOperation,
    Transaction,
    TransactionType,
    User,
)

__all__ = [
    "User",
    "Category",
    "MonthlyBudget",
    "SalaryDayChange",
    "Transaction",
    "Settings",
    "PendingStatement",
    "StatementAccount",
    "StatementOperation",
    "CategoryGroup",
    "TransactionType",
]
