"""Statement import. Every name and number here is made up: never paste rows of a real statement."""

from datetime import date, datetime
from types import SimpleNamespace

import pytest

from app.core.errors import InvalidInputError
from app.finance.models import Category, CategoryGroup, StatementAccount, StatementOperation, Transaction, TransactionType
from app.finance.services import bank_statement, freedom_statement, kaspi_statement, statement_import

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
        monkeypatch.setattr(bank_statement, "parse_pdf", lambda *_: kaspi_statement.parse_text(statement(*rows)))
        res = client.post("/statements/parse", data={"bank": "kaspi"}, files={"file": ("s.pdf", b"%PDF", "application/pdf")})
        assert res.status_code == 200, res.text
        return res.json()
    return _upload


@pytest.fixture
def confirm(client):
    def _confirm(parsed: dict, category_id: int | None = 2):
        fields = ("op_date", "amount", "kind", "details", "ordinal")
        items = [
            {**{f: i[f] for f in fields}, "category_id": None if i["skipped"] else (i["category_id"] or category_id),
             "comment": i["comment"], "duplicate_of": i["duplicate_of"]}
            for i in parsed["items"]
        ]
        return client.post("/statements/import", json={"bank": "kaspi", "account": parsed["account"], "covered_until": parsed["covered_until"], "items": items})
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


@pytest.fixture
def pdf(monkeypatch):
    """Make the PDF reader return these page texts."""
    def _pdf(*texts: str):
        pages = [SimpleNamespace(extract_text=lambda text=text, **_: text) for text in texts]
        monkeypatch.setattr(bank_statement, "PdfReader", lambda _: SimpleNamespace(pages=pages))
    return _pdf


def parse_error(client, bank: str) -> str:
    res = client.post("/statements/parse", data={"bank": bank}, files={"file": ("x.pdf", b"hello", "application/pdf")})
    assert res.status_code == 422, res.text
    return res.json()["detail"]


def test_unreadable_file(client):
    assert "Не удалось прочитать файл" in parse_error(client, "kaspi")


def test_some_other_pdf(client, pdf):
    pdf("Меню ресторана")
    assert "не похоже на выписку Freedom" in parse_error(client, "freedom")


def test_statement_of_the_other_bank(client, pdf):
    pdf(statement(BUS))
    assert "Это выписка Kaspi Gold, а выбран Freedom" in parse_error(client, "freedom")


def freedom(*pages: str, **totals: str) -> str:
    header = "\n".join([
        'АО "Фридом Банк Казахстан"', "Выписка по карте Deposit Card", "за период с 20.12.2026 по 25.12.2026",
        "KZ00000A000001234USD USD 0.00 $", "KZ00000A000005678KZT KZT 10.00 ₸",
        *(f"{kind} {totals.get(kind.split()[0], '0.00')}₸" for kind in freedom_statement.KINDS if kind != "Сумма в обработке"),
        f"Сумма в обработке {totals.get('Held', '0.00')}₸",
    ])
    table = "Подлинность справки\nДата Сумма Валюта Операция Детали\n"
    return "\f".join([header, *(table + page for page in pages)])


SPLIT = freedom_statement.CELL_BREAK


def test_freedom_joins_a_row_split_between_pages():
    parsed = freedom_statement.parse_text(freedom(
        "24.12.2026\n -800.00 ₸ KZT Сумма в \nобработке IP TEST ASTANA KZ\n"
        "24.12.2026 -1,500.50 ₸ KZT Покупка PIZZA ASTANA KZ\n"
        f"{SPLIT}Перевод вклада по Договору \n№KZ1 от \n24.12.2026. Вкладчик: Тестова\n",
        "24.12.2026 +3,000.00 ₸ KZT Пополнение А.\n"
        "23.12.2026 -700.00 ₸ KZT Платеж ТОО \"Shop\" За оплату билета\n/услугу/продукты /товар заказ 77 Shop\n"
        "23.12.2026 -100.00 ₸ KZT Перевод Асем Т. Безвозмездный перевод\n",
        Held="800.00", Покупка="-1,500.50", Пополнение="+3,000.00", Платеж="-700.00", Перевод="-100.00",
    ).replace("Платеж по кредиту -700.00", "Платеж по кредиту 0.00"))
    assert (parsed.account, parsed.covered_until) == ("5678", date(2026, 12, 25))
    assert [(r.amount, r.kind, r.details, r.skip_note is not None) for r in parsed.rows] == [
        # A held amount is already a purchase, so it is not imported again once the bank confirms it.
        (-80000, "Покупка", "IP TEST ASTANA KZ", False),
        (-150050, "Покупка", "PIZZA ASTANA KZ", False),
        (300000, "Пополнение", "С вклада", True),
        (-70000, "Платеж", 'ТОО "Shop"', False),
        (-10000, "Перевод", "Асем Т.", False),
    ]


def test_freedom_account_number_without_currency_inside():
    page = "24.12.2026 -500.00 ₸ KZT Покупка SHOP ASTANA KZ\n"
    text = freedom(page, Покупка="-500.00")
    plain = text.replace("KZ00000A000001234USD", "KZ000000000000001234").replace("KZ00000A000005678KZT", "KZ000000000000005678")
    assert plain != text
    assert freedom_statement.parse_text(plain).account == freedom_statement.parse_text(text).account == "5678"


def test_freedom_details_continued_on_the_next_page():
    parsed = freedom_statement.parse_text(freedom(
        "24.12.2026 -10.00 ₸ KZT Покупка LONG SHOP\n",
        "ASTANA KZ\n24.12.2026 -20.00 ₸ KZT Покупка B\n", Покупка="-30.00",
    ))
    assert [r.details for r in parsed.rows] == ["LONG SHOP ASTANA KZ", "B"]


@pytest.mark.parametrize("row, total", [
    ("24.12.2026 -10.00 ₸ KZT Покупка A", "-20.00"),  # a row was lost
    ("24.12.2026 -10.00 ₸ KZT Новинка A", "0.00"),  # an unknown kind of operation
])
def test_freedom_refuses_what_it_does_not_understand(row, total):
    with pytest.raises(InvalidInputError, match="не сошлись"):
        freedom_statement.parse_text(freedom(row, Покупка=total))


CLOUD = "24.12.2026 -20.00 $ USD Покупка CLOUD SUB US\n24.12.2026 -300.00 ₸ KZT Покупка SHOP\n"


def test_freedom_converts_by_the_rate_hidden_in_the_total():
    parsed = freedom_statement.parse_text(freedom(CLOUD, Покупка="-9,310.40"))  # 300 + 20 * 450.52
    assert [(r.amount, r.original) for r in parsed.rows] == [(-901040, "20.00 USD"), (-30000, None)]


@pytest.mark.parametrize("total, extra, error", [
    ("-300.00", "", "не сошлись"),  # nothing left for the dollars
    ("-9,310.47", "", "не сошлись"),  # no rate with two decimals gives this: something was not read
    ("-15,000.00", "24.12.2026 -5.00 € EUR Покупка B\n", "EUR и USD"),
])
def test_freedom_refuses_when_the_rate_is_unclear(total, extra, error):
    with pytest.raises(InvalidInputError, match=error):
        freedom_statement.parse_text(freedom(CLOUD + extra, Покупка=total))


def test_foreign_purchase_is_recognised_after_the_rate_changes(client, db, monkeypatch, fake_openai):
    def parse(total: str) -> dict:
        monkeypatch.setattr(bank_statement, "parse_pdf", lambda *_: freedom_statement.parse_text(freedom(CLOUD, Покупка=total)))
        return client.post("/statements/parse", data={"bank": "freedom"}, files={"file": ("s.pdf", b"%PDF", "application/pdf")}).json()

    def save(items: list[dict]):
        fields = ("op_date", "amount", "kind", "details", "ordinal")
        return client.post("/statements/import", json={
            "bank": "freedom", "account": "5678", "covered_until": "2026-12-25",
            "items": [{**{f: i[f] for f in fields}, "category_id": 2} for i in items],
        })

    older, newer = parse("-9,310.40"), parse("-9,500.00")
    assert older["items"][0]["amount"] != newer["items"][0]["amount"]
    assert save(older["items"]).status_code == 201
    assert parse("-9,500.00")["items"] == []
    assert save(newer["items"][:1]).status_code == 409  # a review left open on the phone
    saved = db.query(Transaction).filter(Transaction.amount == 9010).one()
    assert saved.comment == "CLOUD SUB US (20.00 USD)"


def test_person_paid_in_foreign_currency_is_still_a_person():
    assert statement_import._PERSON.match("Асем Т. (10.00 USD)")
    assert not statement_import._PERSON.match("CLOUD SUB (10.00 USD)")


def test_loan_payment_and_nameless_top_up_are_left_to_the_person(upload, confirm, fake_openai):
    rows = ["- 9 000,00 ₸   Перевод на свой      Оплата Kaspi Кредита", "+ 10,00 ₸   Пополнение      Пополнение."]
    first = upload(*(f"24.12.26 {r}" for r in rows))
    assert [(i["category_id"], i["skipped"]) for i in first["items"]] == [(None, False)] * 2
    for item in first["items"]:
        item["skipped"] = True
    confirm(first)
    assert [i["skipped"] for i in upload(*(f"25.12.26 {r}" for r in rows))["items"]] == [True, False]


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


def test_days_missing_between_statements_are_refused(client, db, upload, confirm, fake_openai):
    parsed = upload(TAXI)  # covers 20.12–25.12
    confirm(parsed)
    account = db.query(StatementAccount).one()
    assert account.covered_until == date(2026, 12, 25)
    # Starting on the last covered day is fine; a day later would lose that day's evening.
    account.covered_until = date(2026, 12, 20)
    db.commit()
    assert upload(TAXI)["items"] == []
    account.covered_until = date(2026, 12, 19)
    db.commit()
    res = client.post("/statements/parse", data={"bank": "kaspi"}, files={"file": ("s.pdf", b"%PDF", "application/pdf")})
    assert res.status_code == 422
    assert "Возьмите период с 19.12" in res.json()["detail"]


def test_correcting_a_shop_once_changes_its_next_suggestion(client, db, upload, confirm, fake_openai):
    shop = "- 500,00 ₸   Покупка      ИП ТЕСТОВ"
    confirm(upload(f"24.12.26 {shop}"))
    client.patch(f"/transactions/{db.query(Transaction).one().id}", json={"category_id": 1})
    assert upload(f"24.12.26 {shop}", f"25.12.26 {shop}")["items"][0]["category_id"] == 1


def test_what_a_person_must_see(upload, confirm, fake_openai):
    fake_openai.payload = {"categories": {"0": 2}}
    rows = [TAXI, "24.12.26 - 5 000,00 ₸   Снятие      Банкомат", "24.12.26 + 700,00 ₸   Покупка      SHOES"]
    first = upload(*rows)
    # An LLM guess and a refund need eyes; cash does not.
    assert [i["review"] for i in first["items"]] == [True, False, True]
    confirm(first)
    assert upload(*rows, TAXI.replace("24.12", "25.12"))["items"][0]["review"] is False


def test_renaming_once_names_the_shop_next_time(client, db, upload, confirm, fake_openai):
    shop = "- 500,00 ₸   Покупка      ИП ТЕСТОВ"
    confirm(upload(f"24.12.26 {shop}"))
    client.patch(f"/transactions/{db.query(Transaction).one().id}", json={"comment": "шаурма у дома"})
    again = upload(f"24.12.26 {shop}", f"25.12.26 {shop}")
    assert (again["items"][0]["comment"], again["items"][0]["details"]) == ("шаурма у дома", "ИП ТЕСТОВ")
    confirm(again)
    assert [t.comment for t in db.query(Transaction)] == ["шаурма у дома"] * 2


def test_hand_typed_purchase_is_not_counted_twice(client, db, upload, confirm, fake_openai):
    typed = {"category_id": 2, "amount": 1991, "comment": "такси домой", "transaction_date": "2026-12-20"}
    assert client.post("/transactions", json=typed).status_code == 201
    t = db.query(Transaction).one()
    t.transaction_date = datetime(2026, 12, 24, 18, 30)  # 23:30 in Almaty
    db.commit()
    # Two equal rides, one of them typed: only one is a duplicate.
    parsed = upload(TAXI, TAXI, BUS)
    assert [i["duplicate_of"] for i in parsed["items"]] == [t.id, None, None]
    assert "такси домой" in parsed["items"][0]["note"]
    assert confirm(parsed).json() == {"saved": 2, "skipped": 1}
    # Remembered as that expense; its comment is not taken for the shop's name.
    later = upload(TAXI, TAXI, BUS, TAXI.replace("24.12", "25.12"))["items"][0]
    assert (later["category_id"], later["skipped"], later["comment"], later["duplicate_of"]) == (2, False, None, None)


def test_hidden_expense_is_not_revealed_as_a_duplicate(client, upload, db, fake_openai):
    client.post("/transactions/hidden", json={"category_id": 2, "amount": 1991, "comment": "сюрприз", "transaction_date": "2026-12-20"})
    t = db.query(Transaction).execution_options(include_hidden=True).one()
    t.transaction_date = datetime(2026, 12, 24, 7, 0)
    db.commit()
    assert upload(TAXI)["items"][0]["duplicate_of"] is None


def test_double_submit_saves_once(upload, confirm, db, fake_openai):
    parsed = upload(TAXI, BUS)
    assert confirm(parsed).status_code == 201
    assert confirm(parsed).status_code == 409
    assert db.query(Transaction).count() == 2


def test_saved_transaction(upload, confirm, db, fake_openai):
    confirm(upload(TAXI))
    t = db.query(Transaction).one()
    assert (t.amount, t.comment, t.source, t.user_id, t.category_id) == (1991, "TAXI.GO", "statement", 1, 2)


def test_only_our_share_is_recorded_and_the_operation_is_still_recognised(client, upload, confirm, db, fake_openai):
    parsed = upload(TAXI)
    def send(share: int):
        item = {k: parsed["items"][0][k] for k in ("op_date", "amount", "kind", "details", "ordinal")}
        return client.post("/statements/import", json={
            "bank": "kaspi", "account": parsed["account"], "covered_until": parsed["covered_until"],
            "items": [{**item, "category_id": 2, "share": share}],
        })
    assert (send(0).status_code, send(1992).status_code) == (422, 422)
    assert send(1200).status_code == 201
    t = db.query(Transaction).one()
    assert (t.amount, db.query(StatementOperation).one().amount) == (1200, -199050)
    assert upload(TAXI)["items"] == []
    # Corrected later in the history: the same.
    client.patch(f"/transactions/{t.id}", json={"amount": 900})
    assert upload(TAXI)["items"] == []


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
    # A shop is settled; money to a person may be for anything, so it is always shown again.
    assert [i["review"] for i in again["items"]] == [True, False]
    assert fake_openai.chat_prompts[1:] == []


def test_person_gets_the_last_category_as_a_suggestion_but_not_the_name(client, db, upload, confirm, fake_openai):
    transfer = "- 9 000,00 ₸   Перевод      Асем Т."
    confirm(upload(f"24.12.26 {transfer}"), category_id=1)
    client.patch(f"/transactions/{db.query(Transaction).one().id}", json={"comment": "обед"})
    item = upload(f"25.12.26 {transfer}")["items"][0]
    assert (item["category_id"], item["review"], item["skipped"], item["comment"]) == (1, True, False, None)


def test_import_rejects_wrong_direction_and_saves_nothing(upload, confirm, db, fake_openai):
    db.add(Category(id=4, name="Кафе", group=CategoryGroup.COMFORT, type=TransactionType.EXPENSE, icon="☕"))
    db.commit()
    assert confirm(upload(TAXI, "24.12.26 + 800,00 ₸   Пополнение      Асем Т."), 4).status_code == 422
    db.rollback()
    assert db.query(Transaction).count() == db.query(StatementOperation).count() == 0
