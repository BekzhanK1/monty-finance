"""Bank statement → reviewed transactions: what is new, what it probably is, and saving the decisions."""

import json
import re
from collections import Counter, defaultdict
from datetime import date, timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import DomainError, InvalidInputError, NotFoundError
from app.finance.models import Category, PendingStatement, StatementAccount, StatementOperation, Transaction, TransactionSource, TransactionType, User
from app.finance.schemas import StatementDraft, StatementImportRequest, StatementImportResponse, StatementItemKey
from app.finance.services import expense_parser
from app.finance.services.bank_statement import Statement, StatementRow
from app.finance.services.budget_period_service import date_range_to_datetimes
from app.finance.services.export_service import to_local
from app.finance.services.siri_logger import SiriLog

PURCHASE = "Покупка"
# Kinds whose details name a shop or a service; the rest name people. "Разное" is a fee in Kaspi.
ASK_LLM = (PURCHASE, "Платеж", "Разное")
REFUND_NOTE = "Возврат: если покупка уже записана, исправьте её"
SKIPPED_BEFORE = "В прошлый раз не учитывали"
FX_DIFFERENCE = "Курсовая разница"
ALREADY_IMPORTED = "Часть операций уже загружена. Откройте выписку ещё раз."
# The original amount that _number adds to the details of a foreign-currency operation.
_ORIGINAL = re.compile(r" \([\d,.]+ [A-Z]{3}\)$")
# "Айгерім Б.": a person paid by QR. Their name is not sent to the LLM.
_PERSON = re.compile(rf"^\S+ \w\.(?:{_ORIGINAL.pattern})?$")


def _is_person(draft: StatementDraft) -> bool:
    """Money to or from a person. A purchase is not one: a seller paid by QR sells the same thing every time."""
    return draft.kind != PURCHASE and _PERSON.match(draft.details) is not None


Key = tuple[date, int, str, str, int]


class AlreadyImportedError(DomainError):
    status_code = 409


def _key(item: StatementItemKey | StatementOperation) -> Key:
    """What makes an operation the same one in the next statement.

    Freedom converts foreign amounts by the rate of the day the statement was made, so their tenge value
    changes from file to file. The original amount in the details does not: only the direction is left here.
    """
    amount = item.amount
    if _ORIGINAL.search(item.details):
        amount = 1 if amount > 0 else -1
    return (item.op_date, amount, item.kind, item.details, item.ordinal)


def _number(rows: list[StatementRow]) -> list[StatementDraft]:
    """Number equal lines within a day; see StatementOperation for why."""
    seen: Counter = Counter()
    drafts = []
    for row in rows:
        original = f" ({row.original})" if row.original else ""
        details = row.details[:255 - len(original)] + original
        line = (row.op_date, row.amount, row.kind, details)
        seen[line] += 1
        drafts.append(StatementDraft(
            op_date=row.op_date, amount=row.amount, kind=row.kind, details=details, ordinal=seen[line],
            skipped=row.skip_note is not None, note=row.skip_note,
        ))
    return drafts


def _imported_keys(db: Session, bank: str, account: str, since: date) -> set[Key]:
    rows = db.query(StatementOperation).filter_by(bank=bank, account=account).filter(StatementOperation.op_date >= since)
    return {_key(row) for row in rows}


def _skip(draft: StatementDraft, note: str) -> None:
    draft.skipped, draft.note = True, note


def _cancel_refunded(drafts: list[StatementDraft]) -> None:
    """A purchase and its full refund are two lines that add up to nothing: skip both."""
    purchases: dict[tuple[str, int], list[StatementDraft]] = defaultdict(list)
    for draft in drafts:
        if draft.kind == PURCHASE and draft.amount < 0:
            purchases[draft.details, -draft.amount].append(draft)
    for refund in drafts:
        if refund.kind != PURCHASE or refund.amount <= 0:
            continue
        match = next((p for p in purchases[refund.details, refund.amount] if p.op_date <= refund.op_date), None)
        if match:
            purchases[refund.details, refund.amount].remove(match)
            _skip(match, "Покупка отменена")
            _skip(refund, "Возврат отменённой покупки")


def _apply_history(db: Session, drafts: list[StatementDraft]) -> None:
    """Repeat the last decision for the same counterparty, including later corrections of category and name."""
    names = {d.details for d in drafts}
    rows = (
        db.query(StatementOperation, Transaction)
        .outerjoin(Transaction, Transaction.id == StatementOperation.transaction_id)
        .filter(StatementOperation.details.in_(names))
        .order_by(StatementOperation.op_date, StatementOperation.id)
        .all()
    )
    last: dict[tuple, tuple[bool, int | None]] = {}
    names_given: dict[str, str] = {}
    for op, transaction in rows:
        category_id = transaction.category_id if transaction else None
        # A hand-typed duplicate has its own comment, which is not a name for the shop.
        if transaction and transaction.source == TransactionSource.STATEMENT.value:
            names_given[op.details] = transaction.comment or ""
        # A skipped purchase was a one-off (say, a refund), not a rule for the shop.
        if category_id is not None or (op.skipped and op.kind != PURCHASE):
            last[op.kind, op.amount > 0, op.details] = (op.skipped, category_id)
    for draft in drafts:
        if draft.details.strip(" .") in ("", draft.kind):
            continue  # "Пополнение." names nobody, so the last decision says nothing about this one
        # A shop means one thing, a person may be paid for anything: the last decision is only a suggestion.
        person = _is_person(draft)
        if not person and (name := names_given.get(draft.details)) and name != draft.details:
            draft.comment = name
        if found := last.get((draft.kind, draft.amount > 0, draft.details)):
            draft.category_id, draft.review = found[1], person
            if found[0]:
                _skip(draft, SKIPPED_BEFORE)


def _ask_llm(merchants: list[str], categories: list[Category]) -> dict[str, int]:
    """Merchant names → category ids. A failure only means more manual choices, never an error."""
    log = SiriLog()
    catalog = [{"id": c.id, "name": c.name} for c in categories]
    names = {i: _ORIGINAL.sub("", name) for i, name in enumerate(merchants)}
    prompt = (
        "Определи категорию расхода для каждого продавца из банковской выписки (Казахстан).\n"
        f"Категории: {json.dumps(catalog, ensure_ascii=False)}\n"
        f"Продавцы: {json.dumps(names, ensure_ascii=False)}\n"
        "Если по названию нельзя понять, что это (например, ИП с фамилией), ставь null, не угадывай.\n"
        'Ответь строго JSON: {"categories": {"0": 5, "1": null}}'
    )
    try:
        response = expense_parser.get_openai_client().chat.completions.create(
            model=expense_parser.PARSE_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
            response_format={"type": "json_object"},
            timeout=30,
        )
        answer = json.loads(response.choices[0].message.content or "{}").get("categories") or {}
        allowed = {c.id for c in categories}
        return {
            name: answer[str(i)] for i, name in enumerate(merchants)
            if isinstance(answer.get(str(i)), int) and answer[str(i)] in allowed
        }
    except Exception as exc:
        log.error("statement categories failed", exc=exc)
        return {}


def _suggest(db: Session, drafts: list[StatementDraft]) -> None:
    undecided = [d for d in drafts if not d.skipped]
    _apply_history(db, undecided)

    categories = db.query(Category).order_by(Category.id).all()
    by_name = {(c.name.casefold(), c.type): c.id for c in categories}
    to_ask: dict[str, list[StatementDraft]] = defaultdict(list)
    for draft in undecided:
        if draft.skipped or draft.category_id:
            continue
        income = draft.amount > 0
        if income and (draft.kind == PURCHASE or "Возврат" in draft.details):
            fx = FX_DIFFERENCE in draft.details
            _skip(draft, FX_DIFFERENCE if fx else REFUND_NOTE)
            draft.review = not fx
        elif same := by_name.get((draft.details.casefold(), TransactionType.INCOME if income else TransactionType.EXPENSE)):
            draft.category_id = same  # "Зарплата" → «Зарплата»
        elif draft.kind in ASK_LLM and not _PERSON.match(draft.details):
            to_ask[draft.details].append(draft)
    if to_ask:
        expenses = [c for c in categories if c.type == TransactionType.EXPENSE]
        for name, category_id in _ask_llm(list(to_ask), expenses).items():
            for draft in to_ask[name]:
                draft.category_id, draft.review = category_id, True
    for draft in undecided:
        draft.review = draft.review or not (draft.skipped or draft.category_id)


def _mark_duplicates(db: Session, drafts: list[StatementDraft]) -> None:
    """Same day, amount and direction as something typed in by hand: most likely the same purchase."""
    candidates = [d for d in drafts if not d.skipped]
    if not candidates:
        return
    start, end = date_range_to_datetimes(min(d.op_date for d in candidates), max(d.op_date for d in candidates))
    linked = {row.transaction_id for row in db.query(StatementOperation.transaction_id).filter(StatementOperation.transaction_id.isnot(None))}
    typed: dict[tuple[date, int, bool], list[Transaction]] = defaultdict(list)
    for t in db.query(Transaction).filter(
        Transaction.source != TransactionSource.STATEMENT.value,
        Transaction.transaction_date >= start,
        Transaction.transaction_date <= end,
    ):
        if t.id not in linked:
            typed[to_local(t.transaction_date).date(), t.amount, t.category.type == TransactionType.INCOME].append(t)
    for draft in candidates:
        if same := typed[draft.op_date, _tenge(draft.amount), draft.amount > 0]:
            found = same.pop()  # one typed transaction explains one operation
            _skip(draft, f"Похоже, уже записано вручную: {found.comment or found.category.name}")
            draft.duplicate_of, draft.review = found.id, True


def _account_rows(db: Session, bank: str, account: str) -> list[StatementAccount]:
    """One account is one row, whoever uploads. Two are only possible if both people were first at the same moment."""
    return db.query(StatementAccount).filter_by(bank=bank, account=account).order_by(StatementAccount.id).all()


def _require_no_gap(db: Session, statement: Statement) -> None:
    """The last covered day must be in the new statement: that file was made before the day was over."""
    known_until = max((r.covered_until for r in _account_rows(db, statement.bank, statement.account)), default=None)
    if known_until and statement.covered_from > known_until:
        raise InvalidInputError(
            f"Выписка начинается с {statement.covered_from:%d.%m}, а прошлая была по {known_until:%d.%m}: "
            f"часть трат потеряется. Возьмите период с {known_until:%d.%m} или раньше, повторы я уберу сам."
        )


def review(db: Session, user: User, statement: Statement) -> tuple[list[StatementDraft], int]:
    """New operations with suggestions, and how many of the statement's lines are already imported."""
    _require_no_gap(db, statement)
    since = settings.STATEMENT_IMPORT_SINCE
    drafts = _number([row for row in statement.rows if row.op_date >= since])
    imported = _imported_keys(db, statement.bank, statement.account, since)
    new = [d for d in drafts if _key(d) not in imported]
    if not new:
        # Nothing to confirm, but the data is now known to be complete up to this day.
        _mark_covered(db, user, statement.bank, statement.account, statement.covered_until)
        db.commit()
    _cancel_refunded(new)
    _suggest(db, new)
    _mark_duplicates(db, new)
    return new, len(drafts) - len(new)


# An account with no uploads for this long is considered abandoned.
_ACTIVE_DAYS = 30


def _mark_covered(db: Session, user: User, bank: str, account: str, until: date) -> None:
    """The account goes to whoever uploaded last, so a partner's file sent once does not stay with you."""
    rows = _account_rows(db, bank, account)
    until = max([until, *(r.covered_until for r in rows)])
    for extra in rows[1:]:
        db.delete(extra)
    db.flush()  # deletes go first: the unique key must not see both rows with one owner
    if rows:
        rows[0].user_id, rows[0].covered_until = user.id, until
    else:
        db.add(StatementAccount(user_id=user.id, bank=bank, account=account, covered_until=until))
    db.query(PendingStatement).filter_by(bank=bank, account=account).filter(PendingStatement.covered_until <= until).delete()


def remember_pending(db: Session, user: User, statement: Statement, telegram_file_id: str) -> None:
    """One waiting file per account: a newer statement holds everything the older one did."""
    waiting = db.query(PendingStatement).filter_by(bank=statement.bank, account=statement.account)
    if waiting.filter(PendingStatement.covered_until > statement.covered_until).first():
        return
    waiting.delete()
    db.add(PendingStatement(
        user_id=user.id, bank=statement.bank, account=statement.account,
        covered_until=statement.covered_until, telegram_file_id=telegram_file_id,
    ))
    db.commit()


def pending(db: Session, user: User) -> list[PendingStatement]:
    return db.query(PendingStatement).filter_by(user_id=user.id).order_by(PendingStatement.id).all()


def forget_pending(db: Session, user: User, telegram_file_id: str) -> None:
    db.query(PendingStatement).filter_by(user_id=user.id, telegram_file_id=telegram_file_id).delete()
    db.commit()


def active_accounts(db: Session, user: User | None = None) -> list[StatementAccount]:
    query = db.query(StatementAccount).filter(
        StatementAccount.covered_until >= expense_parser.local_today() - timedelta(days=_ACTIVE_DAYS)
    )
    if user:
        query = query.filter(StatementAccount.user_id == user.id)
    return query.order_by(StatementAccount.id).all()


def covered_until(db: Session) -> date | None:
    """The day up to which every active account is known: the most outdated one decides."""
    return min((a.covered_until for a in active_accounts(db)), default=None)


def _tenge(tiyn: int) -> int:
    """Monty counts whole tenge; half rounds up, and an operation never becomes zero."""
    return max(1, (abs(tiyn) + 50) // 100)


def save(db: Session, user: User, body: StatementImportRequest) -> StatementImportResponse:
    # The unique key compares tenge, so it misses a foreign operation reviewed from two statements.
    imported = _imported_keys(db, body.bank, body.account, min(i.op_date for i in body.items))
    if any(_key(i) in imported for i in body.items):
        raise AlreadyImportedError(ALREADY_IMPORTED)
    try:
        saved = _add_all(db, user, body)
        _mark_covered(db, user, body.bank, body.account, body.covered_until)
        db.commit()
    except IntegrityError as exc:
        # A double tap, or both people uploading the same file: the unique key keeps the first one.
        db.rollback()
        raise AlreadyImportedError(ALREADY_IMPORTED) from exc
    return StatementImportResponse(saved=saved, skipped=len(body.items) - saved)


def _add_all(db: Session, user: User, body: StatementImportRequest) -> int:
    categories = {c.id: c for c in db.query(Category).all()}
    typed_ids = {i.duplicate_of for i in body.items if i.duplicate_of and i.category_id is None}
    typed = {t.id for t in db.query(Transaction).filter(Transaction.id.in_(typed_ids))} if typed_ids else set()
    saved = 0
    for item in body.items:
        transaction = None
        # Linked to the hand-typed transaction: remembered as that expense, not as "never count this".
        duplicate_of = item.duplicate_of if item.category_id is None and item.duplicate_of in typed else None
        if item.category_id is not None:
            category = categories.get(item.category_id)
            if category is None:
                raise NotFoundError("Категория не найдена. Загрузите выписку ещё раз.")
            if (category.type == TransactionType.INCOME) != (item.amount > 0):
                raise InvalidInputError(f"Категория «{category.name}» не подходит операции «{item.details}».")
            if item.share is not None and item.share > _tenge(item.amount):
                raise InvalidInputError(f"Ваша часть больше всей суммы операции «{item.details}».")
            transaction = Transaction(
                user_id=user.id,
                category_id=category.id,
                amount=item.share or _tenge(item.amount),
                comment=(item.comment or "").strip() or item.details,
                transaction_date=expense_parser.transaction_datetime(item.op_date),
                source=TransactionSource.STATEMENT.value,
            )
            db.add(transaction)
            db.flush()  # the id is needed below
            saved += 1
        db.add(StatementOperation(
            user_id=user.id, bank=body.bank, account=body.account,
            op_date=item.op_date, amount=item.amount, kind=item.kind, details=item.details, ordinal=item.ordinal,
            skipped=transaction is None and duplicate_of is None,
            transaction_id=transaction.id if transaction else duplicate_of,
        ))
    return saved
