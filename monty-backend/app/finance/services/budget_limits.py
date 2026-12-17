"""Category limits with history.

A `monthly_budgets` row means "this limit is in force from `period` on". The limit for a period is
the latest row dated on or before its last day, so a change made today applies to the current
period and leaves earlier periods as they were. Rows written before this rule carry their creation
date instead of a period start; the "on or before" read handles both.
"""

from datetime import date

from sqlalchemy import func
from sqlalchemy.orm import Query, Session

from app.finance.models import MonthlyBudget
from app.finance.services.database import get_financial_period
from app.finance.services.expense_parser import local_today
from app.finance.services.settings_service import SettingsService


def budgets_as_of(db: Session, day: date) -> Query:
    """Per category, the limit row in force on `day`."""
    latest = (
        db.query(MonthlyBudget.category_id, func.max(MonthlyBudget.period).label("period"))
        .filter(MonthlyBudget.period <= day)
        .group_by(MonthlyBudget.category_id)
        .subquery()
    )
    return db.query(MonthlyBudget).join(
        latest,
        (MonthlyBudget.category_id == latest.c.category_id) & (MonthlyBudget.period == latest.c.period),
    )


def limits_as_of(db: Session, day: date) -> dict[int, int]:
    return {b.category_id: b.limit_amount for b in budgets_as_of(db, day)}


def current_budgets(db: Session) -> Query:
    return budgets_as_of(db, local_today())


def set_category_limit(db: Session, *, category_id: int, limit_amount: int) -> MonthlyBudget:
    """Sets the limit from the current period on; repeated changes in one period edit one row."""
    period_start, _ = get_financial_period(local_today(), SettingsService.get_salary_day(db))
    row = (
        db.query(MonthlyBudget)
        .filter(MonthlyBudget.category_id == category_id, MonthlyBudget.period >= period_start)
        .order_by(MonthlyBudget.period.desc())
        .first()
    )
    if row is None:
        row = MonthlyBudget(category_id=category_id, period=period_start, limit_amount=limit_amount)
        db.add(row)
    else:
        row.limit_amount = limit_amount
    db.flush()
    return row
