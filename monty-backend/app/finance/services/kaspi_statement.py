"""Kaspi Gold statement (PDF) → operations. Plain parsing, no LLM: a wrong amount must fail loudly.

Every statement carries its opening and closing balance, so a parse is accepted only if
opening + all operations == closing. If Kaspi changes the layout and a row stops matching,
the import is refused instead of silently losing money.

Amounts still held by the bank (a clock icon in the PDF) are ordinary operations here: they count at once.
"""

import re
from datetime import date, datetime

from app.finance.services.bank_statement import (
    CASH_NOTE,
    OWN_ACCOUNT_NOTE,
    Bank,
    Statement,
    StatementRow,
    not_reconciled,
)

TITLE = "Kaspi Gold"

_AMOUNT = r"([+-]) ([\d \u00a0]+,\d\d) ₸"
_ROW = re.compile(rf"^(\d\d\.\d\d\.\d\d) {_AMOUNT}\s+(\S.*?)(?:\s{{2,}}(.*))?$")
_BALANCE = re.compile(rf"^\s*Доступно на \d\d\.\d\d\.\d\d {_AMOUNT}")
_ACCOUNT = re.compile(r"Номер счета:\s*(KZ\w+)")
_PERIOD = re.compile(r"Kaspi Gold за период с (\d\d\.\d\d\.\d\d) по (\d\d\.\d\d\.\d\d)")
_TABLE_HEADER = re.compile(r"^\s*Дата\s+Сумма\s+Операция")
# A long merchant name wraps to an indented line; the operation column wraps without the indent.
_DETAILS_WRAP = re.compile(r"^\s{3,}(\S.*)$")
_LEGEND = "Сумма заблокирована"


_SKIP_NOTES = {
    "Поступление со": OWN_ACCOUNT_NOTE,
    "Перевод на свой": OWN_ACCOUNT_NOTE,
    "Снятие": CASH_NOTE,
}
# Printed as a transfer to an own account, but things bought on credit appear in no other line.
_LOAN_PAYMENT = "Оплата Kaspi Кредита"


def _date(text: str) -> date:
    return datetime.strptime(text, "%d.%m.%y").date()


def _tiyn(sign: str, text: str) -> int:
    value = int(re.sub(r"\D", "", text))
    return -value if sign == "-" else value


def parse_text(text: str) -> Statement:
    period, account = _PERIOD.search(text), _ACCOUNT.search(text)
    if not period or not account:
        raise not_reconciled(TITLE)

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
        raise not_reconciled(TITLE)
    return Statement(
        bank="kaspi",
        account=account.group(1)[-4:],
        covered_from=_date(period.group(1)),
        covered_until=_date(period.group(2)),
        rows=[
            StatementRow(*r, skip_note=None if r[3].startswith(_LOAN_PAYMENT) else _SKIP_NOTES.get(r[2])) for r in raw
        ],
    )


BANK = Bank(
    title=TITLE,
    marker=re.compile(r"Kaspi Gold за период с"),
    read_page=lambda page: page.extract_text(),
    parse_text=parse_text,
)
