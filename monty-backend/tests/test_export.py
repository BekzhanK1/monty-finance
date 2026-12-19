from datetime import datetime

from app.finance.models import Transaction


def _add(db, when_utc: datetime, amount: int, comment: str = "", user_id: int = 1, category_id: int = 1):
    db.add(Transaction(user_id=user_id, category_id=category_id, amount=amount, comment=comment, transaction_date=when_utc))
    db.commit()


def test_period_is_local_days_inclusive(client, db):
    # 02:00 Almaty on the 10th is 21:00 UTC on the 9th: it belongs to the 10th.
    _add(db, datetime(2026, 12, 9, 21, 0), 100)
    _add(db, datetime(2026, 12, 9, 18, 0), 200)  # 23:00 Almaty on the 9th
    _add(db, datetime(2026, 12, 20, 18, 30), 300)  # 23:30 Almaty on the 20th: last day, still inside

    text = client.get("/transactions/export/csv", params={"start_date": "2026-12-10", "end_date": "2026-12-20"}).text
    amounts = [line.split(",")[4] for line in text.lstrip("\ufeff").splitlines()[1:]]
    assert sorted(amounts) == ["100", "300"]
    assert "2026-12-10 02:00" in text and "2026-12-20 23:30" in text


def test_whole_history_without_dates(client, db):
    _add(db, datetime(2025, 1, 1, 6, 0), 100)
    _add(db, datetime(2026, 12, 1, 6, 0), 200)
    rows = client.get("/transactions/export/csv").text.lstrip("\ufeff").splitlines()
    assert len(rows) == 3


def test_csv_opens_in_excel_and_tsv_pastes_into_columns(client, db):
    _add(db, datetime(2026, 12, 1, 6, 0), 1500, comment="кофе,\tи\nбулка", user_id=2)

    csv_res = client.get("/transactions/export/csv")
    assert csv_res.text.startswith("\ufeff")
    assert "attachment" in csv_res.headers["content-disposition"]

    tsv = client.get("/transactions/export/csv", params={"format": "tsv"}).text
    header, row = tsv.splitlines()
    assert header.split("\t")[0] == "Дата"
    assert row.split("\t") == ["2026-12-01 11:00", "Продукты", "BASE", "EXPENSE", "1500", "Боря", "кофе, и булка"]


def test_bad_date_is_rejected(client):
    assert client.get("/transactions/export/csv", params={"start_date": "вчера"}).status_code == 422
