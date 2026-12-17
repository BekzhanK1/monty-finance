"""Category limits in force for a datetime window + spent per category in it."""

from datetime import date, datetime, time
from typing import List

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.finance.models import Transaction
from app.finance.schemas import BudgetWithSpent
from app.finance.services.budget_limits import budgets_as_of


def spent_by_category_between(db: Session, start: datetime, end: datetime) -> dict[int, int]:
    rows = (
        db.query(
            Transaction.category_id,
            func.coalesce(func.sum(Transaction.amount), 0).label("spent"),
        )
        .filter(
            Transaction.transaction_date >= start,
            Transaction.transaction_date <= end,
        )
        .group_by(Transaction.category_id)
        .all()
    )
    return {int(r.category_id): int(r.spent) for r in rows}


def date_range_to_datetimes(start_d: date, end_d: date) -> tuple[datetime, datetime]:
    start_dt = datetime.combine(start_d, time.min)
    end_dt = datetime.combine(end_d, time.max)
    return start_dt, end_dt


def build_budgets_with_spent(
    db: Session,
    window_start: datetime,
    window_end: datetime,
) -> List[BudgetWithSpent]:
    # Limits as they stood at the window's end, so past periods keep their own limits.
    budgets = budgets_as_of(db, window_end.date()).all()
    spent_map = spent_by_category_between(db, window_start, window_end)
    items: List[BudgetWithSpent] = []
    for budget in budgets:
        category = budget.category
        spent = spent_map.get(budget.category_id, 0)
        remaining = budget.limit_amount - spent
        items.append(
            BudgetWithSpent(
                category_id=category.id,
                category_name=category.name,
                category_icon=category.icon,
                group=category.group.value,
                limit_amount=budget.limit_amount,
                spent=spent,
                remaining=remaining,
            )
        )
    return items
