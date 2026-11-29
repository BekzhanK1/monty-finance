"""Single source of "now" (H-09).

Only `now_utc` lives here so far; the local-day helpers still sit in
`daily_budget.local_day_window` and `expense_parser.local_today` until H-09 moves them.
"""

from datetime import datetime, timezone


def now_utc() -> datetime:
    """Naive UTC, matching how every table stores time."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
