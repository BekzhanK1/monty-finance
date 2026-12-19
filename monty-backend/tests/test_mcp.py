"""The Claude connector end to end, the way claude.ai walks it: register → authorize → link code → token → tools."""

import base64
import hashlib
import secrets
from datetime import datetime
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi.testclient import TestClient

from app.finance.models import Transaction, User

CALLBACK = "https://claude.ai/api/mcp/auth_callback"


@pytest.fixture(scope="module")
def http():
    """Runs the app's lifespan once: the MCP session manager can start only once per process."""
    from app.main import app

    with TestClient(app, base_url="https://api.monty.bekzhan.dev") as client:
        yield client


@pytest.fixture
def as_user(db):
    from app.main import app
    from app.middleware.auth import get_current_user

    def _switch(user_id: int):
        app.dependency_overrides[get_current_user] = lambda: db.get(User, user_id)

    yield _switch
    app.dependency_overrides.clear()


def _register(http, redirect=CALLBACK):
    return http.post("/register", json={
        "redirect_uris": [redirect], "client_name": "Claude", "token_endpoint_auth_method": "none",
        "grant_types": ["authorization_code", "refresh_token"], "response_types": ["code"],
    })


def _pkce():
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    return verifier, challenge


def _login_url(http, client_id, challenge):
    res = http.get("/authorize", params={
        "response_type": "code", "client_id": client_id, "redirect_uri": CALLBACK,
        "code_challenge": challenge, "code_challenge_method": "S256", "state": "st4te",
    }, follow_redirects=False)
    assert res.status_code == 302, res.text
    url = urlparse(res.headers["location"])
    assert url.path == "/mcp/login"
    return f"{url.path}?{url.query}", parse_qs(url.query)["request"][0]


def _connect(http, as_user, user_id=2):
    """Full OAuth dance; returns the token response."""
    client_id = _register(http).json()["client_id"]
    verifier, challenge = _pkce()
    login_path, request_token = _login_url(http, client_id, challenge)
    assert "Подключить Claude" in http.get(login_path).text

    as_user(user_id)
    link = http.post("/claude/link-code").json()["code"]
    res = http.post("/mcp/login", data={"request": request_token, "code": link.lower()}, follow_redirects=False)
    assert res.status_code == 302, res.text
    back = urlparse(res.headers["location"])
    assert f"{back.scheme}://{back.netloc}{back.path}" == CALLBACK
    query = parse_qs(back.query)
    assert query["state"] == ["st4te"]

    res = http.post("/token", data={
        "grant_type": "authorization_code", "code": query["code"][0], "redirect_uri": CALLBACK,
        "client_id": client_id, "code_verifier": verifier,
    })
    assert res.status_code == 200, res.text
    return {**res.json(), "client_id": client_id}


def _call(http, token, tool, **arguments):
    res = http.post("/mcp", headers={
        "Authorization": f"Bearer {token}", "Accept": "application/json, text/event-stream",
    }, json={"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool, "arguments": arguments}})
    return res


def _result(res):
    assert res.status_code == 200, res.text
    body = res.json()
    assert "error" not in body, body
    assert not body["result"].get("isError"), body
    structured = body["result"]["structuredContent"]
    # A list or scalar comes wrapped as {"result": ...}; a dict comes as is.
    return structured["result"] if set(structured) == {"result"} else structured


def test_mcp_needs_a_token_and_points_to_discovery(http):
    res = http.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
                    headers={"Accept": "application/json, text/event-stream"})
    assert res.status_code == 401
    assert "oauth-protected-resource" in res.headers["www-authenticate"]
    meta = http.get("/.well-known/oauth-authorization-server").json()
    assert meta["issuer"].rstrip("/") == "https://api.monty.bekzhan.dev"
    assert meta["registration_endpoint"].endswith("/register")


def test_only_claude_and_loopback_may_receive_codes(http):
    assert _register(http, "https://evil.example/cb").status_code == 400
    assert _register(http, "http://localhost:53682/callback").status_code == 201


def test_wrong_or_reused_link_code_is_refused(http, as_user, db):
    client_id = _register(http).json()["client_id"]
    _, challenge = _pkce()
    _, request_token = _login_url(http, client_id, challenge)
    as_user(1)
    code = http.post("/claude/link-code").json()["code"]

    assert http.post("/mcp/login", data={"request": request_token, "code": "AAAA-AAAA"}).status_code == 400
    assert http.post("/mcp/login", data={"request": request_token, "code": code}, follow_redirects=False).status_code == 302
    assert http.post("/mcp/login", data={"request": request_token, "code": code}).status_code == 400


def test_tools_see_shared_money_but_never_hidden_expenses(http, as_user, db):
    db.add(Transaction(user_id=1, category_id=1, amount=4_200, comment="магнум", transaction_date=datetime.utcnow()))
    db.add(Transaction(user_id=1, category_id=1, amount=77_777, comment="подарок", transaction_date=datetime.utcnow(), is_hidden=True))
    db.commit()
    tokens = _connect(http, as_user, user_id=2)

    rows = _result(_call(http, tokens["access_token"], "get_transactions"))["transactions"]
    assert [(r["amount"], r["who"], r["comment"]) for r in rows] == [(4_200, "Аня", "магнум")]
    assert _result(_call(http, tokens["access_token"], "get_transactions", who="боря"))["transactions"] == []

    summary = _result(_call(http, tokens["access_token"], "get_period_summary"))
    assert summary["totals"]["expense"] == 4_200
    assert "cumulative" not in summary
    assert _result(_call(http, tokens["access_token"], "get_today_budget"))["spent"] == 4_200
    assert {c["name"] for c in _result(_call(http, tokens["access_token"], "list_categories"))} >= {"Продукты"}


def test_refresh_rotates_and_disconnect_revokes(http, as_user, db):
    tokens = _connect(http, as_user, user_id=1)
    refresh = {"grant_type": "refresh_token", "refresh_token": tokens["refresh_token"], "client_id": tokens["client_id"]}
    fresh = http.post("/token", data=refresh)
    assert fresh.status_code == 200, fresh.text
    assert http.post("/token", data=refresh).status_code == 400  # the old refresh token is spent

    assert http.get("/claude").json()["connected_clients"] == 1
    assert http.delete("/claude").status_code == 204
    assert _call(http, fresh.json()["access_token"], "list_categories").status_code == 401
    assert http.get("/claude").json()["connected_clients"] == 0
