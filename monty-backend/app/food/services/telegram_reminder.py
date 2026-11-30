"""Telegram: напоминание про меню на завтра (как вечерний триггер для сводки по финансам)."""

import asyncio
from datetime import date, datetime, timedelta

import pytz
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.config import SessionLocal, settings
from app.food.models import FoodMealSlot, FoodReminderSent
from app.food.models._constants import MVP_HOUSEHOLD_ID

SLOT_LABELS_RU: dict[str, str] = {
    "breakfast": "Завтрак",
    "lunch": "Обед",
    "dinner": "Ужин",
    "snack": "Перекус",
}

SLOT_ORDER = ("breakfast", "lunch", "dinner", "snack")


def _today_almaty() -> date:
    tz = pytz.timezone("Asia/Almaty")
    return datetime.now(tz).date()


def _tomorrow_almaty() -> date:
    return _today_almaty() + timedelta(days=1)


def _already_sent_today(db: Session, *, household_id: int, on_date: date) -> bool:
    return (
        db.query(FoodReminderSent)
        .filter(
            FoodReminderSent.household_id == household_id,
            FoodReminderSent.reminder_date == on_date,
        )
        .first()
        is not None
    )


def _try_reserve_reminder_slot(db: Session, *, household_id: int, on_date: date) -> bool:
    """Reserve send slot before Telegram API call (idempotent per household/day)."""
    if _already_sent_today(db, household_id=household_id, on_date=on_date):
        return False
    try:
        db.add(FoodReminderSent(household_id=household_id, reminder_date=on_date))
        db.commit()
        return True
    except IntegrityError:
        db.rollback()
        return False


def build_tomorrow_menu_message(db: Session, *, household_id: int) -> str:
    tomorrow = _tomorrow_almaty()
    tomorrow_fmt = tomorrow.strftime("%d.%m.%Y")

    slots = (
        db.query(FoodMealSlot)
        .options(selectinload(FoodMealSlot.dish))
        .filter(
            FoodMealSlot.household_id == household_id,
            FoodMealSlot.slot_date == tomorrow,
        )
        .all()
    )

    by_key: dict[str, FoodMealSlot] = {}
    for s in slots:
        prev = by_key.get(s.slot_key)
        if prev is None or prev.id < s.id:
            by_key[s.slot_key] = s

    header = "🍳 <b>Напоминание: кухня на завтра</b>\n\n"
    header += f"<i>Не забудьте подготовить продукты под меню на {tomorrow_fmt}:</i>\n\n"

    if not by_key:
        return (
            header
            + "На завтра в меню пока <b>ничего не запланировано</b>.\n\n"
            + "📅 <b>Составьте расписание</b> в приложении Монти: <b>Кухня → Меню</b> — "
            + "тогда сюда попадут блюда по слотам.\n\n"
            + "Посмотреть неделю без редактирования можно в <b>Food → Гид</b>."
        )

    lines: list[str] = []
    any_filled = False
    for key in SLOT_ORDER:
        slot = by_key.get(key)
        label = SLOT_LABELS_RU.get(key, key)
        if not slot:
            lines.append(f"<b>{label}</b>: —")
            continue
        title = (slot.custom_title or "").strip() if slot.custom_title else ""
        if not title and slot.dish is not None:
            title = (slot.dish.title or "").strip()
        if title:
            lines.append(f"<b>{label}</b>: {title}")
            any_filled = True
        else:
            lines.append(f"<b>{label}</b>: —")

    body = "\n".join(lines)
    if not any_filled:
        return (
            header
            + body
            + "\n\nВ слотах пока нет выбранных блюд — зайдите в <b>Food → Меню</b> и назначьте блюда на завтра."
        )

    return (
        header
        + body
        + "\n\n📝 В <b>Food → Список</b> можно собрать покупки из состава блюд на неделю."
    )


def send_tomorrow_food_telegram_reminder(*, household_id: int = MVP_HOUSEHOLD_ID, force: bool = False) -> bool:
    """`force` (test send from Settings) bypasses the once-a-day guard and does not reserve the day."""
    from telegram import Bot

    if not settings.TELEGRAM_CHAT_ID or not settings.TELEGRAM_BOT_TOKEN:
        print("[Telegram] Food tomorrow reminder SKIPPED - missing chat_id or bot_token")
        return False

    today = _today_almaty()
    db = SessionLocal()
    try:
        if not force and not _try_reserve_reminder_slot(db, household_id=household_id, on_date=today):
            print(
                f"[Telegram] Food tomorrow reminder skipped "
                f"(already reserved for household {household_id} on {today})"
            )
            return False
        message = build_tomorrow_menu_message(db, household_id=household_id)
    finally:
        db.close()

    async def _send() -> None:
        bot = Bot(token=settings.TELEGRAM_BOT_TOKEN)
        await bot.send_message(
            chat_id=settings.TELEGRAM_CHAT_ID,
            text=message,
            parse_mode="HTML",
        )

    try:
        asyncio.run(_send())
        print("[Telegram] Tomorrow food reminder sent successfully")
        return True
    except Exception as e:
        print(
            f"[Telegram] ERROR sending tomorrow food reminder: {e} "
            f"(slot reserved for {today}, will not retry today)"
        )
        return False
