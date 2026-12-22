"""Statements shared to the bot. All names and numbers are made up."""

from datetime import date, timedelta

import pytest

from app.core.config import settings
from app.finance.models import StatementAccount, Transaction
from app.finance.services import bank_statement, kaspi_statement, telegram_statements
from app.finance.services.expense_parser import local_today
from tests.test_statement_import import BUS, TAXI, statement

PDF = {"file_id": "FILE", "mime_type": "application/pdf"}


@pytest.fixture
def bot(db, monkeypatch, fake_openai):
    """Record what the bot sends; Telegram is never called."""
    calls = []
    monkeypatch.setattr(settings, "TELEGRAM_BOT_TOKEN", "test-token")
    monkeypatch.setattr(telegram_statements, "_call", lambda method, **kw: calls.append((method, kw)))
    monkeypatch.setattr(telegram_statements, "download", lambda _: b"%PDF")
    monkeypatch.setattr(bank_statement, "parse_pdf", lambda *_: kaspi_statement.parse_text(statement(TAXI, BUS)))
    fake_openai.payload = {"categories": {"0": 2, "1": 2}}
    return calls


def post(client, update: dict, secret: str | None = None):
    headers = {"X-Telegram-Bot-Api-Secret-Token": secret or telegram_statements.webhook_secret()}
    return client.post(telegram_statements.WEBHOOK_PATH, json=update, headers=headers)


def message(sender: int = 111, **extra) -> dict:
    return {"message_id": 7, "from": {"id": sender}, "chat": {"id": sender, "type": "private"}, **extra}


def press_record(sender: int = 111) -> dict:
    return {"callback_query": {
        "id": "1", "from": {"id": sender}, "data": telegram_statements.RECORD,
        "message": message(999, reply_to_message={"document": PDF}) | {"chat": {"id": sender, "type": "private"}},
    }}


def test_share_then_record_in_one_tap(client, db, bot):
    assert post(client, {"message": message(document=PDF)}).status_code == 200
    _, sent = bot[-1]
    assert "Транспорт: 2 100 ₸ (2)" in sent["text"]
    buttons = [row[0] for row in sent["reply_markup"].inline_keyboard]
    assert buttons[0].text == "Записать всё: 2"
    assert buttons[1].web_app.url == "https://monty.bekzhan.dev/settings?statement=FILE"
    assert db.query(Transaction).count() == 0  # nothing before the tap

    post(client, press_record())
    assert bot[-1][1]["text"] == "✅ Записано: 2, не учтено: 0"
    assert {t.user_id for t in db.query(Transaction).all()} == {1}
    post(client, press_record())
    assert "уже записаны" in bot[-1][1]["text"]
    assert db.query(Transaction).count() == 2


def test_unclear_operations_are_never_recorded_from_chat(client, db, bot, fake_openai):
    fake_openai.payload = {}
    post(client, {"message": message(document=PDF)})
    [[button]] = bot[-1][1]["reply_markup"].inline_keyboard
    assert button.text == "Выбрать категории: 2" and button.web_app
    post(client, press_record())
    assert db.query(Transaction).count() == 0


def test_parse_error_is_sent_to_the_chat(client, bot, monkeypatch):
    monkeypatch.setattr(bank_statement, "parse_pdf", lambda *_: (_ for _ in ()).throw(bank_statement.not_reconciled("Kaspi Gold")))
    post(client, {"message": message(document=PDF)})
    assert "не сошлись" in bot[-1][1]["text"]


def test_strangers_groups_and_forged_requests_get_nothing(client, bot):
    post(client, {"message": message(sender=666, document=PDF)})
    post(client, {"message": message(document=PDF) | {"chat": {"id": 5, "type": "group"}}})
    post(client, press_record(sender=666))
    assert post(client, {"message": message(document=PDF)}, secret="wrong").status_code == 403
    assert bot == []


def test_app_opens_the_file_from_the_chat(client, bot):
    res = client.post("/statements/parse", data={"telegram_file_id": "FILE"})
    assert res.status_code == 200, res.text
    assert (res.json()["bank"], len(res.json()["items"])) == ("kaspi", 2)
    assert client.post("/statements/parse").status_code == 422


def test_freshness_follows_the_most_outdated_account(client, db, bot, monkeypatch):
    monkeypatch.setattr("app.finance.services.expense_parser.local_today", lambda: date(2026, 12, 27))
    assert client.get("/budgets/current").json()["statements_until"] is None
    post(client, press_record())
    assert client.get("/budgets/current").json()["statements_until"] == "2026-12-25"
    db.add(StatementAccount(user_id=2, bank="freedom", account="0001", covered_until=date(2026, 12, 20)))
    db.add(StatementAccount(user_id=2, bank="freedom", account="0002", covered_until=date(2026, 10, 1)))  # abandoned
    db.commit()
    assert client.get("/budgets/current").json()["statements_until"] == "2026-12-20"


def test_reminder_goes_only_to_the_person_who_is_behind(db, bot):
    today = local_today()
    db.add(StatementAccount(user_id=1, bank="kaspi", account="0001", covered_until=today))
    db.add(StatementAccount(user_id=2, bank="freedom", account="0002", covered_until=today - timedelta(days=4)))
    db.commit()
    telegram_statements.send_reminders()
    [(method, sent)] = bot
    assert (method, sent["chat_id"]) == ("send_message", 222)
    assert "Freedom …0002" in sent["text"] and "Kaspi" not in sent["text"]
