"""Perimeter tests: which routes need a token (C-02) and how Telegram login is verified (C-01)."""

import hashlib
import hmac
import json
import re
import time
from urllib.parse import urlencode

import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from app.core.config import settings

BOT_TOKEN = "123456:test-bot-token"

# Routes reachable without a user token, and why.
PUBLIC_ROUTES = {
    # Called by Telegram: checks its own secret header (tests/test_telegram_statements.py).
    ("POST", "/telegram/webhook"),
    ("GET", "/"),  # liveness
    ("GET", "/health"),  # liveness
    ("POST", "/auth/telegram"),  # login: checks the signed initData itself
    ("POST", "/auth/dev"),  # dev login: 404 unless ENABLE_DEV_AUTH
    ("POST", "/integrations/siri/expense"),  # Siri: HTTP Basic credentials
    ("GET", "/integrations/siri/categories"),  # Siri: HTTP Basic credentials
}


@pytest.fixture
def anon_client(db):
    """Client with the real auth dependency: only the database is swapped."""
    from app.core.config import get_db
    from app.main import app

    def _get_db():
        yield db

    app.dependency_overrides[get_db] = _get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def telegram_login(monkeypatch):
    monkeypatch.setattr(settings, "TELEGRAM_BOT_TOKEN", BOT_TOKEN)
    monkeypatch.setattr(settings, "ALLOWED_TELEGRAM_IDS", "[111, 333]")


def _api_routes():
    from app.main import app

    for route in app.routes:
        if isinstance(route, APIRoute):
            for method in route.methods:
                yield method, route.path


def _sign(fields: dict, bot_token: str = BOT_TOKEN) -> str:
    """Builds initData the way Telegram does: HMAC over the sorted key=value lines."""
    check_string = "\n".join(f"{key}={value}" for key, value in sorted(fields.items()))
    secret = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    signature = hmac.new(secret, check_string.encode(), hashlib.sha256).hexdigest()
    return urlencode({**fields, "hash": signature})


def _fields(telegram_id: int = 111, *, auth_date: int | None = None) -> dict:
    user = {"id": telegram_id, "first_name": "Аня", "username": "anya"}
    return {
        "query_id": "AAE-test",
        "user": json.dumps(user, ensure_ascii=False, separators=(",", ":")),
        "auth_date": str(auth_date if auth_date is not None else int(time.time())),
    }


def _login(client: TestClient, init_data: str):
    return client.post("/auth/telegram", json={"initData": init_data})


def test_every_route_outside_the_public_list_needs_a_token(anon_client):
    open_routes = []
    for method, path in _api_routes():
        if (method, path) in PUBLIC_ROUTES:
            continue
        response = anon_client.request(method, re.sub(r"\{[^}]+\}", "1", path))
        if response.status_code != 401:
            open_routes.append((method, path, response.status_code))
    assert open_routes == []


def test_public_route_list_has_no_stale_entries():
    assert PUBLIC_ROUTES <= set(_api_routes())


def test_categories_cannot_be_deleted_without_a_token(anon_client, db):
    from app.finance.models import Category

    assert anon_client.delete("/categories/1").status_code == 401
    assert db.get(Category, 1) is not None


def test_garbage_token_is_rejected(anon_client):
    response = anon_client.get("/categories", headers={"Authorization": "Bearer garbage"})
    assert response.status_code == 401


def test_telegram_login_with_valid_signature_returns_a_working_token(anon_client, telegram_login):
    response = _login(anon_client, _sign(_fields(111)))

    assert response.status_code == 200
    token = response.json()["access_token"]
    me = anon_client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.json()["telegram_id"] == 111


def test_telegram_login_rejects_a_tampered_user(anon_client, telegram_login):
    signed = _sign(_fields(111))
    forged_user = json.dumps({"id": 333, "first_name": "Мэллори"}, separators=(",", ":"))
    tampered = re.sub(r"user=[^&]+", urlencode({"user": forged_user}), signed)

    assert _login(anon_client, tampered).status_code == 403


def test_telegram_login_rejects_init_data_without_hash(anon_client, telegram_login):
    assert _login(anon_client, urlencode(_fields(111))).status_code == 403


def test_telegram_login_rejects_empty_init_data(anon_client, telegram_login, monkeypatch):
    # The old fallback logged empty initData in as telegram_id=0.
    monkeypatch.setattr(settings, "ALLOWED_TELEGRAM_IDS", "[0, 111]")

    assert _login(anon_client, "").status_code == 403


def test_telegram_login_rejects_stale_auth_date(anon_client, telegram_login):
    two_days_ago = int(time.time()) - 2 * 24 * 3600

    assert _login(anon_client, _sign(_fields(111, auth_date=two_days_ago))).status_code == 403


def test_telegram_login_rejects_auth_date_from_the_future(anon_client, telegram_login):
    in_an_hour = int(time.time()) + 3600

    assert _login(anon_client, _sign(_fields(111, auth_date=in_an_hour))).status_code == 403


def test_telegram_login_rejects_signature_from_another_bot(anon_client, telegram_login):
    init_data = _sign(_fields(111), bot_token="999:other-bot")

    assert _login(anon_client, init_data).status_code == 403


def test_telegram_login_is_closed_without_a_bot_token(anon_client, telegram_login, monkeypatch):
    monkeypatch.setattr(settings, "TELEGRAM_BOT_TOKEN", "")

    assert _login(anon_client, _sign(_fields(111), bot_token="")).status_code == 403


def test_telegram_login_rejects_a_signed_user_outside_the_allowlist(anon_client, telegram_login):
    assert _login(anon_client, _sign(_fields(222))).status_code == 403
