"""Category limits in force for a datetime window + spent per category in it."""

from datetime import date, datetime, time, timedelta
from typing import List

import pytz
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.finance.models import Category, Transaction, TransactionType
from app.finance.schemas import BudgetWithSpent
from app.finance.services.budget_limits import limits_as_of
from app.finance.services.expense_parser import APP_TIMEZONE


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


def _local_midnight_utc(day: date) -> datetime:
    return APP_TIMEZONE.localize(datetime.combine(day, time.min)).astimezone(pytz.utc).replace(tzinfo=None)


def date_range_to_datetimes(start_d: date, end_d: date) -> tuple[datetime, datetime]:
    """Naive-UTC [start, end] covering local (Almaty) days start_d..end_d, matching how transactions are stored.

    A period starting on the 10th starts at 00:00 Almaty time (19:00 UTC on the 9th), so a coffee
    at 02:00 on payday belongs to the new period.
    """
    return _local_midnight_utc(start_d), _local_midnight_utc(end_d + timedelta(days=1)) - timedelta(microseconds=1)


def build_budgets_with_spent(
    db: Session,
    window_start: datetime,
    window_end: datetime,
) -> List[BudgetWithSpent]:
    """Every expense category with its limit (0 = no limit) and what was spent in the window.

    Categories without a limit are listed too, so their spending still counts against the plan.
    """
    # Limits as they stood at the window's end, so past periods keep their own limits.
    limits = limits_as_of(db, window_end.date())
    spent_map = spent_by_category_between(db, window_start, window_end)
    categories = db.query(Category).filter(Category.type == TransactionType.EXPENSE).order_by(Category.id).all()
    items: List[BudgetWithSpent] = []
    for category in categories:
        limit = limits.get(category.id, 0)
        spent = spent_map.get(category.id, 0)
        if limit == 0 and spent == 0 and category.id not in limits:
            # Never budgeted and nothing spent: nothing to show.
            continue
        items.append(
            BudgetWithSpent(
                category_id=category.id,
                category_name=category.name,
                category_icon=category.icon,
                group=category.group.value,
                limit_amount=limit,
                spent=spent,
                remaining=limit - spent,
            )
        )
    return items
