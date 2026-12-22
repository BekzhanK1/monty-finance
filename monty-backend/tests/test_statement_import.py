"""Statement import. Every name and number here is made up: never paste rows of a real statement."""

from datetime import date

import pytest

from app.core.errors import InvalidInputError
from app.finance.models import Category, CategoryGroup, StatementOperation, Transaction, TransactionType
from app.finance.services import kaspi_statement

BUS = "24.12.26 - 110,00 ₸   Покупка      Автобус"
TAXI = "24.12.26 - 1 990,50 ₸   Покупка      TAXI.GO"


def statement(*rows: str, closing: str | None = None) -> str:
    """Statement text the way pypdf reads it; the closing balance follows from the rows unless given."""
    total = 100_000_00
    for row in rows:
        if match := kaspi_statement._ROW.match(row):
            total += kaspi_statement._tiyn(match.group(2), match.group(3))
    sign = "-" if total < 0 else "+"
    closing = closing or f"{sign} {abs(total) // 100},{abs(total) % 100:02d}"
    return "\n".join([
        "АО «Kaspi Bank», БИК CASPKZKA, www.kaspi.kz",
        "по Kaspi Gold за период с 20.12.26 по 25.12.26",
        "Тестова Номер карты: *0000",
        "Анна Номер счета: KZ00000A000000001234",
        f"Доступно на 25.12.26: {closing} ₸ Валюта счета: теңге",
        "Доступно на 20.12.26 + 100 000,00 ₸    Остаток зарплатных денег 0,00 ₸  ",
        "  Покупки - 1,00 ₸  ",
        f"Доступно на 25.12.26 {closing} ₸  ",
        "Дата Сумма Операция       Детали",
        *rows,
        "    - Сумма заблокирована. Банк ожидает подтверждения от платежной системы.",
    ])


@pytest.fixture
def upload(client, monkeypatch):
    def _upload(*rows: str):
        monkeypatch.setattr(kaspi_statement, "parse_pdf", lambda _: kaspi_statement.parse_text(statement(*rows)))
        res = client.post("/statements/parse", files={"file": ("s.pdf", b"%PDF", "application/pdf")})
        assert res.status_code == 200, res.text
        return res.json()
    return _upload


@pytest.fixture
def confirm(client):
    def _confirm(parsed: dict, category_id: int | None = 2):
        fields = ("op_date", "amount", "kind", "details", "ordinal")
        items = [
            {**{f: i[f] for f in fields}, "category_id": None if i["skipped"] else (i["category_id"] or category_id)}
            for i in parsed["items"]
        ]
        return client.post("/statements/import", json={"bank": "kaspi", "account": parsed["account"], "items": items})
    return _confirm


def test_parse_reads_wrapped_rows_and_page_breaks():
    parsed = kaspi_statement.parse_text(statement(
        "24.12.26 - 29 722,69 ₸   Покупка      ИП ПРЕДПРИНИМАТЕЛЬ",
        '    "ROMASHKA"',
        "24.12.26 + 5 000,00 ₸   Поступление со      С Kaspi Депозита",
        "своего счета  ",
        "24.12.26 - 10 439,07 ₸   Покупка      SHOP",
        "(- 23,20 USD)    ",
        "АО «Kaspi Bank», БИК CASPKZKA, www.kaspi.kz",
        BUS,
    ))
    assert parsed.account == "1234"
    assert parsed.covered_until == date(2026, 12, 25)
    assert [(r.amount, r.kind, r.details) for r in parsed.rows] == [
        (-2972269, "Покупка", 'ИП ПРЕДПРИНИМАТЕЛЬ "ROMASHKA"'),
        (500000, "Поступление со", "С Kaspi Депозита"),
        (-1043907, "Покупка", "SHOP"),
        (-11000, "Покупка", "Автобус"),
    ]


def test_parse_refuses_when_the_balance_does_not_add_up():
    with pytest.raises(InvalidInputError, match="не сошлись"):
        kaspi_statement.parse_text(statement(BUS, closing="+ 100 000,00"))


def test_not_a_statement(client):
    res = client.post("/statements/parse", files={"file": ("x.pdf", b"hello", "application/pdf")})
    assert res.status_code == 422
    assert "не похоже на выписку" in res.json()["detail"]


def test_operations_before_the_start_date_are_ignored(upload, fake_openai):
    parsed = upload(TAXI, "22.12.26 - 500,00 ₸   Покупка      TAXI.GO")
    assert [i["op_date"] for i in parsed["items"]] == ["2026-12-24"]


def test_equal_operations_survive_overlapping_statements(upload, confirm, db, fake_openai):
    assert confirm(upload(BUS, BUS)).json() == {"saved": 2, "skipped": 0}
    # The next statement covers the same day again, now with a third equal ride.
    second = upload(BUS, BUS, BUS)
    assert (len(second["items"]), second["already_imported"]) == (1, 2)
    assert confirm(second).status_code == 201
    assert db.query(Transaction).count() == 3
    assert upload(BUS, BUS, BUS)["items"] == []


def test_double_submit_saves_once(upload, confirm, db, fake_openai):
    parsed = upload(TAXI, BUS)
    assert confirm(parsed).status_code == 201
    assert confirm(parsed).status_code == 409
    assert db.query(Transaction).count() == 2


def test_saved_transaction(upload, confirm, db, fake_openai):
    confirm(upload(TAXI))
    t = db.query(Transaction).one()
    assert (t.amount, t.comment, t.source, t.user_id, t.category_id) == (1991, "TAXI.GO", "statement", 1, 2)


def test_deleted_transaction_does_not_come_back(client, upload, confirm, db, fake_openai):
    confirm(upload(TAXI))
    client.delete(f"/transactions/{db.query(Transaction).one().id}")
    assert upload(TAXI)["items"] == []


def test_own_accounts_cash_and_cancelled_purchases_are_skipped(upload, fake_openai):
    parsed = upload(
        "24.12.26 + 5 000,00 ₸   Поступление со      С Kaspi Депозита",
        "24.12.26 - 5 000,00 ₸   Перевод на свой      На Kaspi Депозит",
        "24.12.26 - 5 000,00 ₸   Снятие      Банкомат",
        "24.12.26 + 3 700,00 ₸   Покупка      SHOES",
        "24.12.26 - 3 700,00 ₸   Покупка      SHOES",
        "24.12.26 - 3 700,00 ₸   Покупка      SHOES",
    )
    # Bought twice, refunded once: one purchase stays.
    assert [i["skipped"] for i in parsed["items"]] == [True, True, True, True, True, False]


def test_suggestions_llm_for_shops_only_and_people_stay_undecided(upload, fake_openai):
    fake_openai.payload = {"categories": {"0": 2, "1": 999, "2": None}}
    parsed = upload(
        TAXI,
        "24.12.26 - 100,00 ₸   Покупка      UNKNOWN SHOP",
        "24.12.26 - 100,00 ₸   Покупка      ИП ИВАНОВ",
        "24.12.26 - 9 000,00 ₸   Перевод      Асем Т.",
        "24.12.26 - 700,00 ₸   Покупка      Əлия Ə.",
        "24.12.26 + 400 000,00 ₸   Пополнение      Зарплата",
    )
    assert [i["category_id"] for i in parsed["items"]] == [2, None, None, None, None, 3]
    assert not any(i["skipped"] for i in parsed["items"])
    assert "Асем" not in fake_openai.chat_prompts[0] and "Əлия" not in fake_openai.chat_prompts[0]


def test_llm_failure_leaves_the_choice_to_the_person(upload, monkeypatch):
    def broken():
        raise RuntimeError("no key")
    monkeypatch.setattr("app.finance.services.expense_parser.get_openai_client", broken)
    assert upload(TAXI)["items"][0]["category_id"] is None


def test_decisions_are_remembered_with_later_corrections(client, upload, confirm, db, fake_openai):
    transfer = "- 9 000,00 ₸   Перевод      Асем Т."
    first = upload(f"24.12.26 {transfer}", TAXI)
    first["items"][0]["skipped"] = True
    confirm(first)
    client.patch(f"/transactions/{db.query(Transaction).one().id}", json={"category_id": 1})

    again = upload(f"25.12.26 {transfer}", TAXI.replace("24.12", "25.12"))
    assert again["items"][0]["skipped"] is True
    assert again["items"][1]["category_id"] == 1
    assert fake_openai.chat_prompts[1:] == []


def test_import_rejects_wrong_direction_and_saves_nothing(upload, confirm, db, fake_openai):
    db.add(Category(id=4, name="Кафе", group=CategoryGroup.COMFORT, type=TransactionType.EXPENSE, icon="☕"))
    db.commit()
    assert confirm(upload(TAXI, "24.12.26 + 800,00 ₸   Пополнение      Асем Т."), 4).status_code == 422
    db.rollback()
    assert db.query(Transaction).count() == db.query(StatementOperation).count() == 0
