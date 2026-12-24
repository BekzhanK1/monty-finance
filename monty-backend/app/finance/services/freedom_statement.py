"""Freedom Bank card statement.

The statement prints no opening balance, but its header has a total for every kind of operation
(the sum of absolute amounts), so each kind is checked separately.

The totals are in tenge even when some rows are not, and the rate itself is not printed. So the rate is
worked out from the total: what the tenge rows leave of it is the foreign rows. It is the bank's rate of
the day the statement was made, not of the purchase.
"""

import re
from datetime import date, datetime

from app.core.errors import InvalidInputError
from app.finance.services.bank_statement import (
    CASH_NOTE,
    OWN_ACCOUNT_NOTE,
    Bank,
    Statement,
    StatementRow,
    not_reconciled,
)

TITLE = "Freedom"
PENDING = "Сумма в обработке"
PURCHASE = "Покупка"
KINDS = ("Платеж по кредиту", PENDING, "Пополнение", "Погашение", "Овердрафт", "Перевод", PURCHASE, "Платеж", "Снятие", "Другое")

_KIND = "|".join(re.escape(kind) for kind in KINDS)  # longer names first: "Платеж по кредиту" before "Платеж"
_HEAD = r"\d\d\.\d\d\.\d{4} [+-]?[\d,]+\.\d\d \S+ [A-Z]{3} "
_ROW = re.compile(rf"(\d\d\.\d\d\.\d{{4}}) ([+-])([\d,]+\.\d\d) \S+ ([A-Z]{{3}}) ({_KIND})(?= |$)")
_TOTAL = re.compile(rf"^\s*({_KIND})\s+[+-]?([\d,]+\.\d\d)\s*₸", re.M)
_PERIOD = re.compile(r"за период с (\d\d\.\d\d\.\d{4}) по (\d\d\.\d\d\.\d{4})")
# The tenge line of the balance table. Some cards print the currency inside the account number too, some do not.
_ACCOUNT = re.compile(r"\bKZ[0-9A-Z]{10,}?(\d{4})(?:KZT)?\s+KZT\b")
_TABLE_HEADER = re.compile(r"Дата\s+Сумма\s+Валюта\s+Операция\s+Детали")
_LEGEND = re.compile(r"Сумма в обработке\. Банк ожидает подтверждения от платежной системы")

# Marks a details cell with no row of its own on this page: the row was split by the page end.
CELL_BREAK = "\x1e"
# Lines of one cell are ~13pt apart, neighbouring cells at least ~19pt.
_CELL_GAP = 16

_OWN = re.compile(r"^(Между своими счетами|Перевод валюты Freedom|Перевод вклада|С вклада)")


def read_page(page) -> str:
    """Page text with CELL_BREAK before a details cell that belongs to the row on the next page."""
    parts: list[str] = []
    last_y: float | None = None

    def visit(text, cm, tm, _font, _size):
        nonlocal last_y
        # pypdf reports a position only for the first fragment of a line; the rest come with zeros.
        if text.strip() and (tm[4] or tm[5]):
            y = tm[4] * cm[1] + tm[5] * cm[3] + cm[5]
            if last_y is not None and last_y - y > _CELL_GAP and not re.match(r"\s*\d\d\.\d\d\.\d{4}\s*$", text):
                parts.append(CELL_BREAK)
            last_y = y
        parts.append(text)

    page.extract_text(visitor_text=visit)
    return "".join(parts) + "\f"


def _date(text: str) -> date:
    return datetime.strptime(text, "%d.%m.%Y").date()


def _tiyn(text: str) -> int:
    return int(re.sub(r"\D", "", text))


def _clean(details: str) -> str:
    """Drop what changes every time (order numbers, references), so the same payee reads the same."""
    if name := re.search(r"ФИО: (.+?)\.{1,2} Мобильный", details):
        return name.group(1).strip(" .") + "."
    if details.startswith("Перевод вклада"):
        return "С вклада"
    if details.startswith("Перевод валюты Freedom"):
        return "Перевод валюты Freedom"
    details = re.split(r" За оплату билета|(?:^| )(?:\. )?(?:Прочие безвозмездные|Безвозмездный) перевод", details)[0]
    return details.strip()


def _rate(kind: str, total: int, rows: list[tuple[int, str]]) -> int | None:
    """Tiyn per one unit of the foreign currency in this kind of operation; None if all of it is in tenge."""
    rest = total - sum(amount for amount, currency in rows if currency == "KZT")
    foreign = [(amount, currency) for amount, currency in rows if currency != "KZT"]
    currencies = sorted({currency for _, currency in foreign})
    if len(currencies) > 1:  # one total cannot give two rates
        raise InvalidInputError(
            f"В выписке Freedom есть «{kind}» сразу в {' и '.join(currencies)}, курс по ней не определить. "
            "Возьмите период короче, чтобы в нём была одна иностранная валюта."
        )
    if not foreign:
        if rest:
            raise not_reconciled(TITLE)
        return None
    amount = sum(a for a, _ in foreign)
    rate = round(rest * 100 / amount) if amount else 0
    # The bank's rate has two decimals. A lost row would give an uneven one, which does not multiply back.
    if rate <= 0 or abs(_convert(amount, rate) - rest) > len(foreign):
        raise not_reconciled(TITLE)
    return rate


def _convert(amount: int, rate: int) -> int:
    return round(amount * rate / 100)


def _row(op_date: str, sign: str, amount: str, currency: str, kind: str, details: str, rate: int | None) -> StatementRow:
    details = _clean(details)
    note = CASH_NOTE if kind == "Снятие" else OWN_ACCOUNT_NOTE if _OWN.match(details) else None
    # A held amount becomes a purchase later: one name for both, or it would be imported twice.
    kind = PURCHASE if kind == PENDING else kind
    value, original = _tiyn(amount), None
    if currency != "KZT":
        value, original = _convert(value, rate), f"{amount} {currency}"
    return StatementRow(_date(op_date), -value if sign == "-" else value, kind, details, note, original)


def parse_text(text: str) -> Statement:
    period, account = _PERIOD.search(text), _ACCOUNT.search(text)
    if not period or not account:
        raise not_reconciled(TITLE)

    raw: list[list[str]] = []
    orphan = ""
    for page in text.split("\f"):
        header = _TABLE_HEADER.search(page)
        if not header:
            continue
        body = _LEGEND.sub("", page[header.end():])
        # Whitespace carries no meaning once the cells are told apart.
        cells = [" ".join(cell.split()) for cell in body.split(CELL_BREAK)]
        matches = [(cell, list(_ROW.finditer(cell))) for cell in cells]
        if sum(len(found) for _, found in matches) != sum(len(re.findall(_HEAD, cell)) for cell in cells):
            raise not_reconciled(TITLE)
        for cell, found in matches:
            before = cell[:found[0].start()].strip() if found else cell
            if before and found and raw:
                raw[-1][5] = f"{raw[-1][5]} {before}".strip()  # the tail of the previous page's row
            elif before:
                orphan = f"{orphan} {before}".strip()
            for i, match in enumerate(found):
                end = found[i + 1].start() if i + 1 < len(found) else len(cell)
                details = f"{orphan} {cell[match.end():end].strip()}".strip()
                orphan = ""
                raw.append([*match.groups(), details])

    by_kind: dict[str, list[tuple[int, str]]] = {kind: [] for kind in KINDS}
    for _, _, amount, currency, kind, _ in raw:
        by_kind[kind].append((_tiyn(amount), currency))
    printed = {kind: _tiyn(amount) for kind, amount in _TOTAL.findall(text[:_TABLE_HEADER.search(text).start()])} if raw else {}
    if orphan or any(kind not in printed for kind in KINDS):
        raise not_reconciled(TITLE)
    rates = {kind: _rate(kind, printed[kind], rows) for kind, rows in by_kind.items()}
    return Statement(
        bank="freedom",
        account=account.group(1),
        covered_from=_date(period.group(1)),
        covered_until=_date(period.group(2)),
        rows=[_row(*r, rate=rates[r[4]]) for r in raw],
    )


BANK = Bank(
    title=TITLE,
    marker=re.compile(r"Фридом Банк[\s\S]*?Выписка по карте"),
    read_page=read_page,
    parse_text=parse_text,
)
