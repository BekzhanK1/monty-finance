"""Statements shared to the bot. All names and numbers are made up."""

from datetime import date, datetime, timedelta

import pytest

from app.core.config import settings
from app.finance.models import PendingStatement, StatementAccount, StatementOperation, Transaction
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


@pytest.fixture
def known(db, client):
    """Both shops were recorded before, so Monty has the person's own decision for them."""
    for name in ("TAXI.GO", "Автобус"):
        t = Transaction(user_id=1, category_id=2, amount=1, comment=name, source="statement", transaction_date=datetime(2026, 12, 1))
        db.add(t)
        db.flush()
        db.add(StatementOperation(user_id=1, bank="kaspi", account="9999", op_date=date(2026, 12, 1), amount=-100,
                                  kind="Покупка", details=name, ordinal=1, skipped=False, transaction_id=t.id))
    db.commit()


def test_share_then_record_in_one_tap(client, db, bot, known):
    assert post(client, {"message": message(document=PDF)}).status_code == 200
    _, sent = bot[-1]
    assert "Транспорт: 2 100 ₸ (2)" in sent["text"]
    buttons = [row[0] for row in sent["reply_markup"].inline_keyboard]
    assert buttons[0].text == "Записать всё: 2"
    assert buttons[1].web_app.url == "https://monty.bekzhan.dev/settings?statement=FILE"
    assert db.query(Transaction).count() == 2  # nothing new before the tap

    post(client, press_record())
    assert bot[-1][1]["text"] == "✅ Записано: 2, не учтено: 0"
    assert {t.user_id for t in db.query(Transaction).all()} == {1}
    post(client, press_record())
    assert "уже записаны" in bot[-1][1]["text"]
    assert db.query(Transaction).count() == 4


def test_refund_is_named_and_blocks_the_one_tap(client, bot, known, monkeypatch):
    refund = "25.12.26 + 5 000,00 ₸   Покупка      SHOES"
    monkeypatch.setattr(bank_statement, "parse_pdf", lambda *_: kaspi_statement.parse_text(statement(TAXI, refund)))
    post(client, {"message": message(document=PDF)})
    sent = bot[-1][1]
    assert "25.12 5 000 ₸, SHOES. Возврат" in sent["text"]
    assert [row[0].text for row in sent["reply_markup"].inline_keyboard] == ["Разобрать: 1"]


def test_new_shops_are_never_recorded_from_chat(client, db, bot):
    # Even with a category guessed by the LLM: a wrong guess would become the rule.
    post(client, {"message": message(document=PDF)})
    [[button]] = bot[-1][1]["reply_markup"].inline_keyboard
    assert button.text == "Разобрать: 2" and button.web_app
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


def test_freshness_follows_the_most_outdated_account(client, db, bot, known, monkeypatch):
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


def test_account_moves_to_whoever_uploaded_last(client, db, bot, known):
    post(client, press_record(sender=111))
    db.expire_all()
    account = db.query(StatementAccount).one()
    assert account.user_id == 1
    # The other person covered more days; then the owner sends the same, older file from their own chat.
    account.covered_until = date(2026, 12, 26)
    db.add(StatementAccount(user_id=2, bank=account.bank, account=account.account, covered_until=date(2026, 12, 24)))
    db.commit()
    post(client, {"message": message(sender=222, document=PDF)})
    assert "новых операций нет" in bot[-1][1]["text"]
    db.expire_all()
    account = db.query(StatementAccount).one()
    assert (account.user_id, account.covered_until) == (2, date(2026, 12, 26))


def waiting(client) -> list[str]:
    return [p["telegram_file_id"] for p in client.get("/statements/pending").json()]


def test_shared_file_waits_in_the_app_until_recorded(client, db, bot, known):
    post(client, {"message": message(document=PDF)})
    post(client, {"message": message(document=PDF | {"file_id": "SAME-DAY"})})
    assert waiting(client) == ["SAME-DAY"]  # one per account
    assert client.get("/statements/pending").json()[0]["covered_until"] == "2026-12-25"
    post(client, press_record())
    assert waiting(client) == []
    post(client, {"message": message(document=PDF)})  # nothing new in it
    assert waiting(client) == []


def test_waiting_file_belongs_to_whoever_shared_it(client, db, bot):
    post(client, {"message": message(sender=222, document=PDF)})
    assert waiting(client) == []  # the client is user 1
    client.delete("/statements/pending", params={"telegram_file_id": "FILE"})
    db.expire_all()
    assert db.query(PendingStatement).one().user_id == 2


def test_older_file_does_not_replace_a_newer_one_and_can_be_dropped(client, db, bot):
    db.add(PendingStatement(user_id=1, bank="kaspi", account="1234", covered_until=date(2026, 12, 30), telegram_file_id="NEW"))
    db.commit()
    account = kaspi_statement.parse_text(statement(TAXI, BUS)).account
    db.query(PendingStatement).update({"account": account})
    db.commit()
    post(client, {"message": message(document=PDF)})
    assert waiting(client) == ["NEW"]
    assert client.delete("/statements/pending", params={"telegram_file_id": "NEW"}).status_code == 204
    assert waiting(client) == []


def test_reminder_says_when_the_file_is_already_here(db, bot):
    old = local_today() - timedelta(days=5)
    db.add(StatementAccount(user_id=1, bank="kaspi", account="0001", covered_until=old))
    db.add(PendingStatement(user_id=1, bank="kaspi", account="0001", covered_until=local_today(), telegram_file_id="F"))
    db.commit()
    telegram_statements.send_reminders()
    assert "выписка ждёт разбора в Monty" in bot[-1][1]["text"]
