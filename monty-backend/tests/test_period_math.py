"""Budget numbers that people read off the home screen: period edges in local time, every expense counts."""

from datetime import date, datetime

from app.finance.models import Category, CategoryGroup, MonthlyBudget, Transaction, TransactionType
from app.finance.services.budget_period_service import date_range_to_datetimes
from app.finance.services.daily_budget import compute_day_budget
from tests.finance_factory import base_salary_day


def test_period_edges_are_local_almaty_midnights():
    start, end = date_range_to_datetimes(date(2026, 3, 10), date(2026, 4, 9))
    # Almaty is UTC+5: 00:00 on the 10th is 19:00 UTC on the 9th.
    assert start == datetime(2026, 3, 9, 19, 0)
    assert end == datetime(2026, 4, 9, 18, 59, 59, 999999)


def test_spending_after_local_midnight_on_payday_belongs_to_the_new_period(db):
    db.add(base_salary_day(10))
    db.add(MonthlyBudget(category_id=1, period=date(2026, 1, 1), limit_amount=100_000))
    # 02:00 on 10 March in Almaty = 21:00 UTC on 9 March.
    db.add(Transaction(user_id=1, category_id=1, amount=3_000, transaction_date=datetime(2026, 3, 9, 21, 0)))
    db.commit()

    new_period = compute_day_budget(db, date(2026, 3, 10))
    old_period = compute_day_budget(db, date(2026, 3, 9))
    assert (new_period.period_start, new_period.spent) == (date(2026, 3, 10), 3_000)
    assert old_period.spent == 0


def test_expenses_in_categories_without_a_limit_count_against_the_plan(db):
    db.add(base_salary_day(1))
    db.add(Category(id=4, name="Кафе", group=CategoryGroup.COMFORT, type=TransactionType.EXPENSE, icon="☕"))
    db.add(MonthlyBudget(category_id=1, period=date(2026, 1, 1), limit_amount=100_000))
    db.add(Transaction(user_id=1, category_id=4, amount=7_000, transaction_date=datetime(2026, 3, 5, 7, 0)))
    db.commit()

    day = compute_day_budget(db, date(2026, 3, 5))
    assert (day.limit, day.spent, day.spent_today, day.remaining) == (100_000, 7_000, 7_000, 93_000)
    cafe = next(b for b in day.budgets if b.category_id == 4)
    assert (cafe.limit_amount, cafe.spent) == (0, 7_000)
    # Never budgeted and nothing spent: not listed.
    assert 2 not in {b.category_id for b in day.budgets}
