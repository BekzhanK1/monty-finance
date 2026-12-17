"""Salary day history: a new salary day starts at the next payday and never re-cuts past periods."""

from datetime import date, timedelta

import pytest

from app.finance.models import SalaryDayChange
from app.finance.services.salary_schedule import BASE_DATE, SalaryRule, SalarySchedule, first_payday_on_or_after
from tests.finance_factory import base_salary_day

TODAY = date(2026, 3, 15)


def _schedule(*changes: tuple[date, date, int], base: int = 10) -> SalarySchedule:
    rules = [SalaryRule(BASE_DATE, BASE_DATE, base)] + [SalaryRule(*c) for c in changes]
    return SalarySchedule(tuple(rules))


def _assert_contiguous(schedule: SalarySchedule, first: date, last: date) -> None:
    day = first
    start, end = schedule.period(day)
    while day <= last:
        assert start <= day <= end
        if day == end:
            next_start, next_end = schedule.period(day + timedelta(days=1))
            assert next_start == end + timedelta(days=1)
            start, end = next_start, next_end
        day += timedelta(days=1)


@pytest.mark.parametrize(
    "day, salary_day, expected",
    [
        (date(2026, 3, 15), 15, date(2026, 3, 15)),
        (date(2026, 3, 15), 25, date(2026, 3, 25)),
        (date(2026, 3, 15), 10, date(2026, 4, 10)),
        (date(2026, 2, 10), 31, date(2026, 2, 28)),
        (date(2026, 3, 31), 31, date(2026, 3, 31)),
    ],
)
def test_first_payday_on_or_after(day, salary_day, expected):
    assert first_payday_on_or_after(day, salary_day) == expected


def test_later_salary_day_shortens_the_current_period_and_keeps_the_past():
    schedule = _schedule((TODAY, date(2026, 3, 25), 25))

    assert schedule.period(date(2026, 3, 1)) == (date(2026, 2, 10), date(2026, 3, 9))
    assert schedule.period(TODAY) == (date(2026, 3, 10), date(2026, 3, 24))
    assert schedule.period(date(2026, 3, 25)) == (date(2026, 3, 25), date(2026, 4, 24))


def test_old_payday_after_the_change_no_longer_starts_a_period():
    # 10 → 11 on Mar 15: Apr 10 is not a payday any more, the period runs to the first 11th.
    schedule = _schedule((TODAY, date(2026, 4, 11), 11))

    assert schedule.period(date(2026, 3, 12)) == (date(2026, 3, 10), date(2026, 4, 10))
    assert schedule.period(date(2026, 4, 10)) == (date(2026, 3, 10), date(2026, 4, 10))
    assert schedule.period(date(2026, 4, 11)) == (date(2026, 4, 11), date(2026, 5, 10))


def test_change_on_the_new_payday_starts_a_period_that_day():
    schedule = _schedule((TODAY, TODAY, 15))

    assert schedule.period(date(2026, 3, 14)) == (date(2026, 3, 10), date(2026, 3, 14))
    assert schedule.period(TODAY) == (date(2026, 3, 15), date(2026, 4, 14))


def test_salary_day_31_in_february():
    schedule = _schedule((date(2026, 2, 10), date(2026, 2, 28), 31))

    assert schedule.period(date(2026, 2, 20)) == (date(2026, 2, 10), date(2026, 2, 27))
    assert schedule.period(date(2026, 2, 28)) == (date(2026, 2, 28), date(2026, 3, 30))


def test_periods_stay_contiguous_across_changes():
    schedules = [
        _schedule((TODAY, date(2026, 3, 25), 25)),
        _schedule((TODAY, date(2026, 4, 11), 11)),
        _schedule((TODAY, TODAY, 15), (date(2026, 5, 2), date(2026, 5, 5), 5)),
        _schedule((date(2026, 2, 10), date(2026, 2, 28), 31), base=1),
    ]
    for schedule in schedules:
        _assert_contiguous(schedule, date(2025, 12, 1), date(2026, 8, 31))


def test_empty_history_means_salary_on_the_first():
    assert SalarySchedule(()).period(TODAY) == (date(2026, 3, 1), date(2026, 3, 31))


# --- API ---------------------------------------------------------------------------------------


@pytest.fixture
def on_day(monkeypatch):
    """Sets "today" for the settings and analytics routers."""

    def _set(day: date) -> None:
        monkeypatch.setattr("app.finance.routers.settings.local_today", lambda: day)
        monkeypatch.setattr("app.finance.routers.analytics.local_today", lambda: day)

    _set(TODAY)
    return _set


def _rules(db) -> list[tuple[date, date, int]]:
    rows = db.query(SalaryDayChange).order_by(SalaryDayChange.starts_on, SalaryDayChange.id)
    return [(r.changed_on, r.starts_on, r.salary_day) for r in rows]


def _set_salary_day(client, value: str):
    return client.post("/settings", json={"key": "salary_day", "value": value})


def test_changing_salary_day_keeps_previous_periods(client, db, on_day):
    db.add(base_salary_day(10))
    db.commit()

    assert _set_salary_day(client, "25").status_code == 200

    assert client.get("/settings").json()["salary_day"] == "25"
    overview = client.get("/analytics/overview", params={"start_date": "2026-03-10", "end_date": "2026-03-24"})
    assert overview.json()["previous"]["start"] == "2026-02-10"
    assert overview.json()["previous"]["end"] == "2026-03-09"
    trends = client.get("/analytics/trends", params={"periods": 3}).json()
    assert [(p["start"], p["end"]) for p in trends] == [
        ("2026-01-10", "2026-02-09"),
        ("2026-02-10", "2026-03-09"),
        ("2026-03-10", "2026-03-24"),
    ]


def test_second_change_on_the_same_day_replaces_the_first(client, db, on_day):
    db.add(base_salary_day(10))
    db.commit()

    _set_salary_day(client, "25")
    _set_salary_day(client, "20")

    assert _rules(db) == [(BASE_DATE, BASE_DATE, 10), (TODAY, date(2026, 3, 20), 20)]


def test_reverting_before_the_new_payday_leaves_no_change(client, db, on_day):
    db.add(base_salary_day(10))
    db.commit()

    _set_salary_day(client, "25")
    on_day(date(2026, 3, 16))
    _set_salary_day(client, "10")

    assert _rules(db) == [(BASE_DATE, BASE_DATE, 10)]


def test_first_salary_day_applies_to_all_history(client, db, on_day):
    _set_salary_day(client, "10")

    assert _rules(db) == [(BASE_DATE, BASE_DATE, 10)]


@pytest.mark.parametrize("value", ["0", "32", "abc", ""])
def test_invalid_salary_day_is_rejected(client, db, on_day, value):
    assert _set_salary_day(client, value).status_code == 422
    assert _rules(db) == []
