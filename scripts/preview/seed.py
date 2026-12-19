"""Seed the local preview DB with a demo household so every screen has something to show.

Run by scripts/preview/run.sh against the preview backend only: it refuses any STAGE but DEV.
Idempotent — safe to run on every start.
"""

import json
import os
import sys
import urllib.request

sys.path.insert(0, os.getcwd())  # run from monty-backend/

from app.core.config import SessionLocal, settings  # noqa: E402
from app.finance.models import Category, CategoryGroup, TransactionType, User  # noqa: E402

API = os.environ.get("PREVIEW_API", "http://localhost:8011")

CATEGORIES = [
    ("Продукты", "🛒", CategoryGroup.BASE, TransactionType.EXPENSE, 120_000),
    ("Транспорт", "🚕", CategoryGroup.BASE, TransactionType.EXPENSE, 40_000),
    ("Коммуналка", "💡", CategoryGroup.BASE, TransactionType.EXPENSE, 35_000),
    ("Кафе", "☕", CategoryGroup.COMFORT, TransactionType.EXPENSE, 30_000),
    ("Подарки", "🎁", CategoryGroup.COMFORT, TransactionType.EXPENSE, 15_000),
    ("Подушка", "🛟", CategoryGroup.SAVINGS, TransactionType.EXPENSE, 50_000),
    ("Зарплата", "💰", CategoryGroup.INCOME, TransactionType.INCOME, 0),
]
SETTINGS = {"expected_income": "450000", "salary_day": "10", "target_amount": "3000000", "target_date": "2027-06-01"}


def call(method: str, path: str, body: dict | None = None, token: str | None = None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(body).encode() if body is not None else None
    with urllib.request.urlopen(urllib.request.Request(API + path, data=data, method=method, headers=headers)) as r:
        return json.load(r)


def seed_db() -> dict[str, int]:
    db = SessionLocal()
    try:
        if db.get(User, 1) is None:
            db.add(User(id=1, telegram_id=111, first_name="Демо", is_active=True, household_id=1))
        for name, icon, group, kind, _ in CATEGORIES:
            if db.query(Category).filter_by(name=name).first() is None:
                db.add(Category(name=name, icon=icon, group=group, type=kind))
        db.commit()
        return {c.name: c.id for c in db.query(Category).all()}
    finally:
        db.close()


def main() -> None:
    if settings.STAGE != "DEV":
        sys.exit("preview seed refuses to run outside STAGE=DEV")
    ids = seed_db()
    token = call("POST", "/auth/dev")["access_token"]
    for name, _, _, _, limit in CATEGORIES:
        if limit:
            call("POST", "/settings/budgets", {"category_id": ids[name], "limit_amount": limit}, token)
    for key, value in SETTINGS.items():
        call("POST", "/settings", {"key": key, "value": value}, token)
    print(f"preview: seeded {len(ids)} categories")


if __name__ == "__main__":
    main()
