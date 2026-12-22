from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime
import pytz

from app.core.config import SessionLocal, settings
from app.finance.services.digest_service import send_evening_summary, send_morning_summary
from app.finance.services.notification_settings import NOTIFICATIONS, get_notification, parse_time
from app.finance.services.telegram_statements import send_reminders

TIMEZONE = pytz.timezone("Asia/Almaty")
scheduler = AsyncIOScheduler(timezone=TIMEZONE)


# Notification id → (sender, job name). Senders also back the "send test" button in Settings.
SENDERS = {
    "morning": (send_morning_summary, "Telegram: morning budget summary"),
    "evening": (send_evening_summary, "Telegram: evening day summary"),
}
assert SENDERS.keys() == NOTIFICATIONS.keys()


def _job_id(notification_id: str) -> str:
    return f"notify_{notification_id}"


def _run(notification_id: str):
    sender, name = SENDERS[notification_id]
    try:
        sender()
        print(f"[{datetime.now()}] {name}: done")
    except Exception as e:
        print(f"[{datetime.now()}] {name}: error {e}")


def apply_notification_schedule(db) -> None:
    """(Re)register notification jobs from the settings table; disabled ones are removed."""
    for notification_id in NOTIFICATIONS:
        config = get_notification(db, notification_id)
        job_id = _job_id(notification_id)
        if not (settings.NOTIFICATIONS_ENABLED and config["enabled"]):
            if scheduler.get_job(job_id):
                scheduler.remove_job(job_id)
            continue
        hour, minute = parse_time(config["time"])
        scheduler.add_job(
            _run,
            trigger=CronTrigger(hour=hour, minute=minute, timezone=TIMEZONE),
            args=[notification_id],
            id=job_id,
            name=SENDERS[notification_id][1],
            replace_existing=True,
        )


def setup_scheduler():
    db = SessionLocal()
    try:
        apply_notification_schedule(db)
    finally:
        db.close()

    # Wednesday and Sunday evening: often enough to act on the numbers, rare enough to keep doing it.
    scheduler.add_job(
        send_reminders,
        trigger=CronTrigger(day_of_week="wed,sun", hour=20, timezone=TIMEZONE),
        id="statement_reminder",
        name="Telegram: statement reminder",
        replace_existing=True,
    )

    print("Scheduler configured:")
    for job in scheduler.get_jobs():
        print(f"  - {job.name}: {job.trigger}")
