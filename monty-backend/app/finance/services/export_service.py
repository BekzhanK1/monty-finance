"""Transactions as flat rows: the CSV/TSV export and the MCP `transactions` tool read the same thing."""

import csv
import io
from dataclasses import dataclass
from datetime import date, datetime

import pytz
from sqlalchemy.orm import Session, joinedload

from app.finance.models import Transaction
from app.finance.services.budget_period_service import date_range_to_datetimes
from app.finance.services.expense_parser import APP_TIMEZONE

HEADER = ["Дата", "Категория", "Группа", "Тип", "Сумма", "Кто", "Комментарий"]


@dataclass(frozen=True)
class ExportRow:
    local_time: datetime
    category: str
    group: str
    type: str
    amount: int
    who: str
    comment: str

    def cells(self) -> list:
        return [self.local_time.strftime("%Y-%m-%d %H:%M"), self.category, self.group, self.type,
                self.amount, self.who, self.comment]


def to_local(utc_naive: datetime) -> datetime:
    """Stored naive UTC → Almaty wall-clock time, which is what people remember."""
    return pytz.utc.localize(utc_naive).astimezone(APP_TIMEZONE).replace(tzinfo=None)


def export_rows(
    db: Session,
    start: date | None = None,
    end: date | None = None,
    *,
    category_ids: list[int] | None = None,
    user_ids: list[int] | None = None,
    limit: int | None = None,
) -> list[ExportRow]:
    """Newest first. `start`/`end` are local days, both inclusive; either may be open."""
    query = db.query(Transaction).options(joinedload(Transaction.category), joinedload(Transaction.user))
    if start:
        query = query.filter(Transaction.transaction_date >= date_range_to_datetimes(start, start)[0])
    if end:
        query = query.filter(Transaction.transaction_date <= date_range_to_datetimes(end, end)[1])
    if category_ids is not None:
        query = query.filter(Transaction.category_id.in_(category_ids))
    if user_ids is not None:
        query = query.filter(Transaction.user_id.in_(user_ids))
    query = query.order_by(Transaction.transaction_date.desc(), Transaction.id)
    if limit is not None:
        query = query.limit(limit)
    return [
        ExportRow(
            local_time=to_local(t.transaction_date),
            category=t.category.name,
            group=t.category.group.value,
            type=t.category.type.value,
            amount=t.amount,
            who=t.user.first_name or "",
            comment=t.comment or "",
        )
        for t in query.all()
    ]


def render(rows: list[ExportRow], fmt: str) -> str:
    """`csv` for files; `tsv` for the clipboard, because spreadsheets split pasted tabs into columns."""
    out = io.StringIO()
    if fmt == "tsv":
        for row in [HEADER, *(r.cells() for r in rows)]:
            # A tab or newline inside a comment would break the pasted grid.
            out.write("\t".join(" ".join(str(c).split()) for c in row) + "\n")
    else:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(HEADER)
        writer.writerows(r.cells() for r in rows)
    return out.getvalue()
