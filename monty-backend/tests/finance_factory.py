"""Test data builders for the finance vertical."""

from app.finance.models import SalaryDayChange
from app.finance.services.salary_schedule import BASE_DATE


def base_salary_day(day: int) -> SalaryDayChange:
    """The salary day in force for all of history (what migration 0010 writes from the old setting)."""
    return SalaryDayChange(changed_on=BASE_DATE, starts_on=BASE_DATE, salary_day=day)
