"""Kaspi Gold statement (PDF) → operations. Plain parsing, no LLM: a wrong amount must fail loudly.

Every statement carries its opening and closing balance, so a parse is accepted only if
opening + all operations == closing. If Kaspi changes the layout and a row stops matching,
the import is refused instead of silently losing money.

Amounts still held by the bank (a clock icon in the PDF) are ordinary operations here: they count at once.
"""

import io
import re
from dataclasses import dataclass
from datetime import date, datetime

from pypdf import PdfReader
from pypdf.errors import PyPdfError

from app.core.errors import InvalidInputError

NOT_A_STATEMENT = "Это не похоже на выписку Kaspi Gold. Нужен PDF на русском из приложения Kaspi."
NOT_RECONCILED = "Суммы в выписке не сошлись с остатком, поэтому ничего не загружаю. Похоже, Kaspi изменил формат."

_AMOUNT = r"([+-]) ([\d \u00a0]+,\d\d) ₸"
_ROW = re.compile(rf"^(\d\d\.\d\d\.\d\d) {_AMOUNT}\s+(\S.*?)(?:\s{{2,}}(.*))?$")
_BALANCE = re.compile(rf"^\s*Доступно на \d\d\.\d\d\.\d\d {_AMOUNT}")
_ACCOUNT = re.compile(r"Номер счета:\s*(KZ\w+)")
_PERIOD = re.compile(r"Kaspi Gold за период с \d\d\.\d\d\.\d\d по (\d\d\.\d\d\.\d\d)")
_TABLE_HEADER = re.compile(r"^\s*Дата\s+Сумма\s+Операция")
# A long merchant name wraps to an indented line; the operation column wraps without the indent.
_DETAILS_WRAP = re.compile(r"^\s{3,}(\S.*)$")
_LEGEND = "Сумма заблокирована"


@dataclass(frozen=True)
class StatementRow:
    op_date: date
    amount: int  # signed, in tiyn
    kind: str
    details: str


@dataclass(frozen=True)
class Statement:
    account: str  # last 4 characters of the IBAN: enough to tell accounts apart, useless if leaked
    covered_until: date
    rows: list[StatementRow]


def _date(text: str) -> date:
    return datetime.strptime(text, "%d.%m.%y").date()


def _tiyn(sign: str, text: str) -> int:
    value = int(re.sub(r"\D", "", text))
    return -value if sign == "-" else value


def parse_text(text: str) -> Statement:
    period, account = _PERIOD.search(text), _ACCOUNT.search(text)
    if not period or not account:
        raise InvalidInputError(NOT_A_STATEMENT)

    lines = text.splitlines()
    # The closing balance is printed above the summary too; the summary's own pair comes last.
    balances = [_tiyn(*m.groups()) for m in map(_BALANCE.match, lines) if m]
    raw: list[list] = []
    in_table = False
    for line in lines:
        if _TABLE_HEADER.match(line):
            in_table = True
        elif match := _ROW.match(line):
            day, sign, amount, kind, details = match.groups()
            raw.append([_date(day), _tiyn(sign, amount), kind.strip(), (details or "").strip()])
        elif in_table and raw and _LEGEND not in line and (wrap := _DETAILS_WRAP.match(line)):
            raw[-1][3] = f"{raw[-1][3]} {wrap.group(1).strip()}".strip()

    if len(balances) < 2 or balances[-2] + sum(r[1] for r in raw) != balances[-1]:
        raise InvalidInputError(NOT_RECONCILED)
    return Statement(
        account=account.group(1)[-4:],
        covered_until=_date(period.group(1)),
        rows=[StatementRow(*r) for r in raw],
    )


def parse_pdf(content: bytes) -> Statement:
    try:
        text = "\n".join(page.extract_text() for page in PdfReader(io.BytesIO(content)).pages)
    except (PyPdfError, ValueError, KeyError) as exc:
        raise InvalidInputError(NOT_A_STATEMENT) from exc
    return parse_text(text)
