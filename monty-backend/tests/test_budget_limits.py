"""Limit history: a limit is in force from its period on, so changing it never rewrites past periods."""

from datetime import date

import pytest

from app.finance.models import MonthlyBudget
from app.finance.services.budget_limits import limits_as_of
from tests.finance_factory import base_salary_day

TODAY = date(2026, 3, 15)
MARCH = {"start_date": "2026-03-01", "end_date": "2026-03-31"}
FEBRUARY = {"start_date": "2026-02-01", "end_date": "2026-02-28"}


@pytest.fixture
def march(db, monkeypatch):
    """Salary on the 1st, today is mid-March."""
    monkeypatch.setattr("app.finance.services.budget_limits.local_today", lambda: TODAY)
    db.add(base_salary_day(1))
    db.commit()


def _limit_rows(db, category_id: int) -> list[tuple[date, int]]:
    rows = db.query(MonthlyBudget).filter(MonthlyBudget.category_id == category_id).order_by(MonthlyBudget.period)
    return [(r.period, r.limit_amount) for r in rows]


def _overview_limit(client, params: dict) -> int:
    return client.get("/analytics/overview", params=params).json()["budget_limit"]


def test_limits_as_of_takes_the_latest_row_dated_on_or_before_the_day(db):
    db.add_all([
        MonthlyBudget(category_id=1, period=date(2026, 1, 1), limit_amount=100_000),
        MonthlyBudget(category_id=1, period=date(2026, 3, 1), limit_amount=150_000),
        MonthlyBudget(category_id=2, period=date(2026, 3, 1), limit_amount=50_000),
    ])
    db.commit()

    assert limits_as_of(db, date(2026, 2, 28)) == {1: 100_000}
    assert limits_as_of(db, date(2026, 3, 31)) == {1: 150_000, 2: 50_000}
    assert limits_as_of(db, date(2025, 12, 31)) == {}


def test_changing_a_limit_keeps_the_previous_period_limit(client, db, march):
    db.add(MonthlyBudget(category_id=1, period=date(2026, 1, 1), limit_amount=100_000))
    db.commit()

    assert client.post("/settings/budgets", json={"category_id": 1, "limit_amount": 150_000}).status_code == 200

    assert _overview_limit(client, FEBRUARY) == 100_000
    assert _overview_limit(client, MARCH) == 150_000
    assert _limit_rows(db, 1) == [(date(2026, 1, 1), 100_000), (date(2026, 3, 1), 150_000)]


def test_changes_within_one_period_update_the_same_row(client, db, march):
    # Legacy rows carry whatever date they were created on, not the period start.
    db.add(MonthlyBudget(category_id=1, period=date(2026, 3, 10), limit_amount=100_000))
    db.commit()

    client.post("/settings/budgets", json={"category_id": 1, "limit_amount": 120_000})
    client.post("/settings/budgets", json={"category_id": 1, "limit_amount": 130_000})

    assert _limit_rows(db, 1) == [(date(2026, 3, 10), 130_000)]
    budgets = client.get("/settings/budgets").json()
    assert [(b["category_id"], b["limit_amount"]) for b in budgets] == [(1, 130_000)]


def test_new_category_has_no_limit_in_earlier_periods(client, db, march):
    db.add(MonthlyBudget(category_id=1, period=date(2026, 1, 1), limit_amount=100_000))
    db.commit()

    created = client.post("/categories", json={"name": "Кафе", "group": "COMFORT", "type": "EXPENSE", "icon": "☕"})
    category_id = created.json()["id"]
    client.post("/settings/budgets", json={"category_id": category_id, "limit_amount": 40_000})

    assert _limit_rows(db, category_id) == [(date(2026, 3, 1), 40_000)]
    assert _overview_limit(client, FEBRUARY) == 100_000
    assert _overview_limit(client, MARCH) == 140_000
