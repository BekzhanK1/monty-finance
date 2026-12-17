"""Financial periods from the salary day history.

A period runs from one payday to the day before the next. When the salary day changes, the
current period keeps its start and ends the day before the first new payday on or after the
change date; paydays of the old day after the change date are dropped. Earlier periods keep the
boundaries they had, so analytics and limits of past periods don't shift.
"""

from bisect import bisect_right
from dataclasses import dataclass
from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.finance.models import SalaryDayChange
from app.finance.services.database import _clamped_day, _shift_month, get_financial_period
from app.food.models._constants import MVP_HOUSEHOLD_ID

# The first rule covers all history; migration 0010 writes it with this date.
BASE_DATE = date(1970, 1, 1)
DEFAULT_SALARY_DAY = 1


@dataclass(frozen=True)
class SalaryRule:
    changed_on: date
    starts_on: date
    salary_day: int


def first_payday_on_or_after(day: date, salary_day: int) -> date:
    payday = _clamped_day(day.year, day.month, salary_day)
    if payday >= day:
        return payday
    return _clamped_day(*_shift_month(day.year, day.month, 1), salary_day)


@dataclass(frozen=True)
class SalarySchedule:
    """Rules sorted by `starts_on`; the first one also covers every earlier date."""

    rules: tuple[SalaryRule, ...]

    def period(self, day: date) -> tuple[date, date]:
        """Inclusive [start, end] of the period containing `day`."""
        if not self.rules:
            return get_financial_period(day, DEFAULT_SALARY_DAY)
        index = max(0, bisect_right([r.starts_on for r in self.rules], day) - 1)
        rule = self.rules[index]
        start, end = get_financial_period(day, rule.salary_day)
        if index > 0:
            start = max(start, rule.starts_on)
        if index + 1 < len(self.rules):
            change = self.rules[index + 1]
            if start > change.changed_on:
                start = get_financial_period(change.changed_on, rule.salary_day)[0]
            if end >= change.changed_on:
                end = change.starts_on - timedelta(days=1)
        return start, end

    def salary_day_on(self, day: date) -> int:
        in_force = [r for r in self.rules if r.starts_on <= day] or self.rules[:1]
        return in_force[-1].salary_day if in_force else DEFAULT_SALARY_DAY


def _rows(db: Session):
    # Single household until finance is isolated (M-05).
    return db.query(SalaryDayChange).filter(SalaryDayChange.household_id == MVP_HOUSEHOLD_ID)


def load_schedule(db: Session) -> SalarySchedule:
    rows = _rows(db).order_by(SalaryDayChange.starts_on, SalaryDayChange.id).all()
    return SalarySchedule(tuple(SalaryRule(r.changed_on, r.starts_on, r.salary_day) for r in rows))


def financial_period(db: Session, day: date) -> tuple[date, date]:
    return load_schedule(db).period(day)


def current_salary_day(db: Session) -> int:
    """The latest chosen salary day, even if it starts at the next payday."""
    rules = load_schedule(db).rules
    return rules[-1].salary_day if rules else DEFAULT_SALARY_DAY


def change_salary_day(db: Session, *, salary_day: int, today: date) -> None:
    """Records a new salary day from the next payday on. Changes not yet in force, or made today, are replaced."""
    _rows(db).filter(
        (SalaryDayChange.starts_on > today) | (SalaryDayChange.changed_on == today),
        SalaryDayChange.starts_on > BASE_DATE,
    ).delete(synchronize_session=False)
    db.flush()
    schedule = load_schedule(db)
    if not schedule.rules:
        # Nothing recorded yet: there are no past periods to protect.
        db.add(SalaryDayChange(changed_on=BASE_DATE, starts_on=BASE_DATE, salary_day=salary_day))
    elif schedule.salary_day_on(today) != salary_day:
        db.add(SalaryDayChange(
            changed_on=today, starts_on=first_payday_on_or_after(today, salary_day), salary_day=salary_day,
        ))
    db.flush()
