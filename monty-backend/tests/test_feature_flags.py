"""Telegram notifications are off unless NOTIFICATIONS_ENABLED says otherwise."""

import pytest

from app.core.config import Settings, settings
from app.finance.services import scheduler


class RecordingScheduler:
    def __init__(self):
        self.jobs: dict[str, object] = {}

    def get_job(self, job_id):
        return self.jobs.get(job_id)

    def remove_job(self, job_id):
        self.jobs.pop(job_id)

    def add_job(self, func, **kwargs):
        self.jobs[kwargs["id"]] = func


class ExplodingBot:
    def __init__(self, **_):
        raise AssertionError("Telegram must not be called while notifications are off")


@pytest.fixture
def features_off(monkeypatch):
    monkeypatch.setattr(settings, "NOTIFICATIONS_ENABLED", False)


def test_notifications_are_off_by_default():
    assert Settings(_env_file=None).NOTIFICATIONS_ENABLED is False


def test_notification_settings_answer_404_when_off(client, features_off):
    assert client.get("/settings/notifications").status_code == 404
    assert client.post("/settings/notifications/morning/test").status_code == 404


def test_scheduled_notifications_are_not_registered_when_off(db, features_off, monkeypatch):
    fake = RecordingScheduler()
    fake.jobs["notify_morning"] = object()  # left over from an earlier schedule
    monkeypatch.setattr(scheduler, "scheduler", fake)

    scheduler.apply_notification_schedule(db)

    assert fake.jobs == {}


def test_transaction_notification_is_skipped_when_off(db, features_off, monkeypatch):
    from app.finance.services.digest_service import send_transaction_notification

    monkeypatch.setattr(settings, "TELEGRAM_BOT_TOKEN", "123:token")
    monkeypatch.setattr(settings, "TELEGRAM_CHAT_ID", "-100")
    monkeypatch.setattr("telegram.Bot", ExplodingBot)

    sent = send_transaction_notification(db=db, category_icon="🛒", category_name="Продукты",
                                         amount=1_000, user_name="Аня")

    assert sent is False


def test_unknown_keys_in_env_file_do_not_stop_the_api(tmp_path):
    # Production .env still carries keys of removed services (Journal, Wardrobe).
    env = tmp_path / ".env"
    env.write_text("JOURNAL_ENCRYPTION_KEY=abc\nMEDIA_DIR=media\nWARDROBE_CUTOUT_ENABLED=true\nNOTIFICATIONS_ENABLED=true\n")
    loaded = Settings(_env_file=env)
    assert loaded.NOTIFICATIONS_ENABLED is True
