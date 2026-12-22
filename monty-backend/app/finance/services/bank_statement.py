"""Bank statement PDF → operations, for every supported bank.

A bank module turns text into a `Statement` and must prove it read everything (totals from the
statement's own header). Anything doubtful is an error: a refused file is better than wrong money.
"""

import io
import logging
import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date

from pypdf import PdfReader

from app.core.errors import InvalidInputError

logger = logging.getLogger(__name__)

CASH_NOTE = "Наличные: траты запишите вручную"
OWN_ACCOUNT_NOTE = "Между своими счетами"


@dataclass(frozen=True)
class StatementRow:
    op_date: date
    amount: int  # signed, in tiyn
    kind: str
    details: str
    # Why this is not spending (own accounts, cash); None = ordinary operation.
    skip_note: str | None = None


@dataclass(frozen=True)
class Statement:
    account: str  # last 4 digits: enough to tell accounts apart, useless if leaked
    covered_until: date
    rows: list[StatementRow]


@dataclass(frozen=True)
class Bank:
    title: str
    # A phrase printed in every statement of this bank, and in no other bank's.
    marker: re.Pattern[str]
    read_page: Callable[..., str]
    parse_text: Callable[[str], Statement]


def not_reconciled(bank: str) -> InvalidInputError:
    return InvalidInputError(
        f"Суммы в выписке {bank} не сошлись с её итогами, поэтому ничего не загружаю. Похоже, банк изменил формат."
    )


def parse_pdf(bank_id: str, content: bytes) -> Statement:
    from app.finance.services import freedom_statement, kaspi_statement

    banks = {"kaspi": kaspi_statement.BANK, "freedom": freedom_statement.BANK}
    bank = banks[bank_id]
    try:
        pages = PdfReader(io.BytesIO(content)).pages
        plain = "\n".join(page.extract_text() for page in pages)
        if not bank.marker.search(plain):
            other = next((b.title for b in banks.values() if b.marker.search(plain)), None)
            raise InvalidInputError(
                f"Это выписка {other}, а выбран {bank.title}. Переключите банк и загрузите ещё раз." if other
                else f"Это не похоже на выписку {bank.title}. Нужен PDF на русском из приложения банка."
            )
        return bank.parse_text("\n".join(bank.read_page(page) for page in pages))
    except InvalidInputError:
        raise
    except Exception as exc:  # a broken PDF can fail anywhere inside pypdf; the type only, never the contents
        logger.warning("statement parse failed: bank=%s error=%s", bank_id, type(exc).__name__)
        raise InvalidInputError("Не удалось прочитать файл. Нужен исходный PDF из приложения банка, не скриншот.") from exc
