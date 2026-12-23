"""Statements shared to the bot: PDF in, summary out, saved with one tap when nothing is new to Monty.

Only the Telegram file id is kept between the steps (PendingStatement), so the app can open what is
still waiting. The PDF stays in the chat and is fetched again by that id.
"""

import asyncio
import hashlib
import hmac
import logging
from collections import defaultdict
from datetime import timedelta
from urllib.parse import urlencode

from sqlalchemy.orm import Session
from telegram import Bot, InlineKeyboardButton, InlineKeyboardMarkup, ReplyParameters, WebAppInfo

from app.core.config import SessionLocal, settings
from app.core.errors import DomainError, InvalidInputError
from app.finance.models import Category, User
from app.finance.schemas import StatementDraft, StatementImportItem, StatementImportRequest
from app.finance.services import bank_statement, statement_import
from app.finance.services.expense_parser import local_today

logger = logging.getLogger(__name__)

WEBHOOK_PATH = "/telegram/webhook"
MAX_PDF_BYTES = 5 * 1024 * 1024
RECORD = "statement:record"
HINT = "Пришлите PDF выписки Kaspi Gold или Freedom: в приложении банка «Поделиться» → этот чат."
_BANK_TITLES = {"kaspi": "Kaspi", "freedom": "Freedom"}


def webhook_secret() -> str:
    """Telegram repeats it in every request. Derived from the bot token: no extra setting to keep."""
    return hmac.new(settings.TELEGRAM_BOT_TOKEN.encode(), b"monty-webhook", hashlib.sha256).hexdigest()


async def register_webhook() -> None:
    """Point the bot at this API. Never takes the bot over from another service, never stops the start."""
    if settings.STAGE == "DEV" or not settings.TELEGRAM_BOT_TOKEN:
        return
    url = settings.PUBLIC_API_URL.rstrip("/") + WEBHOOK_PATH
    try:
        async with Bot(settings.TELEGRAM_BOT_TOKEN) as bot:
            current = (await bot.get_webhook_info()).url
            if current and current != url:
                logger.warning("telegram webhook belongs to another service, statements in chat are off")
                return
            await bot.set_webhook(url, secret_token=webhook_secret(), allowed_updates=["message", "callback_query"])
    except Exception as exc:
        logger.warning("telegram webhook not registered: %s", type(exc).__name__)


def _call(method: str, **kwargs):
    async def run():
        async with Bot(settings.TELEGRAM_BOT_TOKEN) as bot:
            return await getattr(bot, method)(**kwargs)
    return asyncio.run(run())


def download(file_id: str) -> bytes:
    async def run() -> bytes:
        async with Bot(settings.TELEGRAM_BOT_TOKEN) as bot:
            file = await bot.get_file(file_id)
            if (file.file_size or 0) > MAX_PDF_BYTES:
                raise InvalidInputError("Файл слишком большой. Выберите период короче.")
            return bytes(await file.download_as_bytearray())
    try:
        return asyncio.run(run())
    except InvalidInputError:
        raise
    except Exception as exc:
        logger.warning("telegram file download failed: %s", type(exc).__name__)
        raise InvalidInputError("Не удалось взять файл из Telegram. Пришлите выписку боту ещё раз.") from exc


def _money(tiyn: int) -> str:
    return f"{abs(tiyn) // 100:,} ₸".replace(",", " ")


def _is_warning(item: StatementDraft) -> bool:
    """A refund or a possible duplicate, as opposed to a person Monty simply asks about every time."""
    return item.review and item.skipped and item.note != statement_import.SKIPPED_BEFORE


def _summary(db: Session, statement: bank_statement.Statement, items: list[StatementDraft]) -> str:
    categories = {c.id: c for c in db.query(Category).all()}
    grouped: dict[int, list[int]] = defaultdict(list)
    for item in items:
        if not item.review and not item.skipped and item.category_id:
            grouped[item.category_id].append(item.amount)
    lines = [f"{_BANK_TITLES[statement.bank]} …{statement.account}, данные по {statement.covered_until:%d.%m}", ""]
    for category_id, amounts in sorted(grouped.items(), key=lambda pair: sum(pair[1])):
        category = categories[category_id]
        lines.append(f"{category.icon} {category.name}: {_money(sum(amounts))} ({len(amounts)})")
    if skipped := sum(i.skipped and not i.review for i in items):
        lines.append(f"Не учитываю: {skipped}")
    # Not counted unless the person says so: these must not hide inside a number.
    for item in items:
        if _is_warning(item):
            lines.append(f"❗ {item.op_date:%d.%m} {_money(item.amount)}, {item.details}. {item.note}")
    if undecided := sum(i.review and not _is_warning(i) for i in items):
        lines.append(f"Ждут вашего решения: {undecided}")
    return "\n".join(lines)[:4000]  # Telegram refuses longer messages


def _app_button(text: str, file_id: str) -> InlineKeyboardButton:
    url = f"{settings.PUBLIC_APP_URL.rstrip('/')}/settings?{urlencode({'statement': file_id})}"
    return InlineKeyboardButton(text, web_app=WebAppInfo(url))


def _read(db: Session, user: User, file_id: str) -> tuple[bank_statement.Statement, list[StatementDraft]]:
    statement = bank_statement.parse_pdf(None, download(file_id))
    items, _ = statement_import.review(db, user, statement)
    return statement, items


def _answer_document(db: Session, user: User, document: dict) -> tuple[str, InlineKeyboardMarkup | None]:
    if document.get("mime_type") != "application/pdf" and not (document.get("file_name") or "").lower().endswith(".pdf"):
        return HINT, None
    statement, items = _read(db, user, document["file_id"])
    if not items:
        return (f"{_BANK_TITLES[statement.bank]} …{statement.account}: новых операций нет, "
                f"данные по {statement.covered_until:%d.%m}."), None
    statement_import.remember_pending(db, user, statement, document["file_id"])
    if unseen := sum(i.review for i in items):
        buttons = [[_app_button(f"Разобрать: {unseen}", document["file_id"])]]
    else:
        buttons = [
            [InlineKeyboardButton(f"Записать всё: {len(items)}", callback_data=RECORD)],
            [_app_button("Проверить", document["file_id"])],
        ]
    return _summary(db, statement, items), InlineKeyboardMarkup(buttons)


def _record(db: Session, user: User, file_id: str) -> tuple[str, InlineKeyboardMarkup | None]:
    statement, items = _read(db, user, file_id)
    if not items:
        return "Эти операции уже записаны.", None
    if unseen := sum(i.review for i in items):
        # Suggestions are computed anew and may differ from the message; never record a guess.
        return "Часть операций нужно проверить.", InlineKeyboardMarkup(
            [[_app_button(f"Разобрать: {unseen}", file_id)]]
        )
    result = statement_import.save(db, user, StatementImportRequest(
        bank=statement.bank, account=statement.account, covered_until=statement.covered_until,
        items=[
            StatementImportItem(
                **i.model_dump(include=set(StatementImportItem.model_fields) - {"category_id", "duplicate_of"}),
                category_id=None if i.skipped else i.category_id,
            ) for i in items
        ],
    ))
    return f"✅ Записано: {result.saved}, не учтено: {result.skipped}", None


def handle_update(update: dict) -> None:
    """Runs after the webhook has answered. Strangers and groups get no reply at all."""
    callback = update.get("callback_query")
    message = (callback or {}).get("message") or update.get("message")
    sender = (callback or message or {}).get("from")
    if not message or not sender or message.get("chat", {}).get("type") != "private":
        return
    chat_id = message["chat"]["id"]
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.telegram_id == sender["id"], User.is_active.is_(True)).first()
        if not user:
            return
        if callback:
            _call("answer_callback_query", callback_query_id=callback["id"])
            document = (message.get("reply_to_message") or {}).get("document")
            if callback.get("data") != RECORD:
                return
            text, keyboard = _guard(lambda: _record(db, user, document["file_id"])) if document else (HINT, None)
            _call("edit_message_text", chat_id=chat_id, message_id=message["message_id"], text=text, reply_markup=keyboard)
            return
        document = message.get("document")
        text, keyboard = _guard(lambda: _answer_document(db, user, document)) if document else (HINT, None)
        _call(
            "send_message", chat_id=chat_id, text=text, reply_markup=keyboard,
            reply_parameters=ReplyParameters(message["message_id"], allow_sending_without_reply=True),
        )
    except Exception as exc:
        # The type only: exception texts may carry names and amounts from the statement.
        logger.error("telegram update failed: %s", type(exc).__name__)
    finally:
        db.close()


def _guard(action) -> tuple[str, InlineKeyboardMarkup | None]:
    try:
        return action()
    except DomainError as exc:
        return exc.message, None


def send_reminders() -> None:
    """Twice a week: remind each person only about their own accounts that have fallen behind."""
    if not settings.TELEGRAM_BOT_TOKEN:
        return
    db = SessionLocal()
    try:
        for user in db.query(User).filter(User.is_active.is_(True)).all():
            stale = [
                a for a in statement_import.active_accounts(db, user)
                if a.covered_until < local_today() - timedelta(days=1)
            ]
            if not stale:
                continue
            waiting = {(p.bank, p.account) for p in statement_import.pending(db, user)}
            lines = [
                f"• {_BANK_TITLES[a.bank]} …{a.account}: "
                + ("выписка ждёт разбора в Monty" if (a.bank, a.account) in waiting else f"данные по {a.covered_until:%d.%m}")
                for a in stale
            ]
            text = "\n".join(["Пора обновить выписки:", *lines, "", "В приложении банка «Поделиться» → этот чат."])
            try:
                _call("send_message", chat_id=user.telegram_id, text=text)
            except Exception as exc:  # one person who never started the bot must not silence the other
                logger.warning("statement reminder not sent: %s", type(exc).__name__)
    finally:
        db.close()
