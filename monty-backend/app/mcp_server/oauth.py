"""OAuth 2.1 authorization server for the MCP connector, on top of the MCP SDK's routes.

The SDK serves discovery, /register, /authorize and /token; this module stores clients and tokens.
Who is logging in is decided by a one-time *link code* the person gets in the Mini App
(Настройки → Claude) and types on our /mcp/login page: no passwords, no Telegram widget.
"""

import hashlib
import secrets
import time
from datetime import datetime, timedelta
from urllib.parse import urlencode, urlparse

from jose import JWTError, jwt
from mcp.server.auth.provider import (
    AccessToken,
    AuthorizationCode,
    AuthorizationParams,
    RefreshToken,
    RegistrationError,
    TokenError,
    construct_redirect_uri,
)
from mcp.shared.auth import OAuthClientInformationFull, OAuthToken
from sqlalchemy.orm import Session

from app.core.clock import now_utc
from app.core.config import SessionLocal, settings
from app.finance.models import User
from app.mcp_server.models import McpClient, McpToken

LINK_TTL = timedelta(minutes=10)
CODE_TTL = timedelta(minutes=5)
ACCESS_TTL = timedelta(hours=1)
REFRESH_TTL = timedelta(days=60)
LOGIN_REQUEST_TTL = timedelta(minutes=15)

# No 0/O, 1/I/L: the code is read off one screen and typed on another.
LINK_ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"
LINK_LENGTH = 8


def _hash(secret: str) -> str:
    return hashlib.sha256(secret.encode()).hexdigest()


def normalize_link_code(raw: str) -> str:
    return "".join(ch for ch in raw.upper() if ch.isalnum())


def issue_link_code(db: Session, user_id: int) -> tuple[str, datetime]:
    """A fresh code replaces any unused one: only the latest code shown on screen works."""
    db.query(McpToken).filter(McpToken.user_id == user_id, McpToken.kind == "link").delete()
    code = "".join(secrets.choice(LINK_ALPHABET) for _ in range(LINK_LENGTH))
    expires_at = now_utc() + LINK_TTL
    db.add(McpToken(kind="link", token_hash=_hash(code), user_id=user_id, scopes=[], data={}, expires_at=expires_at))
    db.commit()
    return f"{code[:4]}-{code[4:]}", expires_at


def connected_clients(db: Session, user_id: int) -> int:
    rows = (
        db.query(McpToken.client_id)
        .filter(McpToken.user_id == user_id, McpToken.kind == "refresh", McpToken.expires_at > now_utc())
        .distinct()
        .all()
    )
    return len(rows)


def disconnect_all(db: Session, user_id: int) -> None:
    db.query(McpToken).filter(McpToken.user_id == user_id).delete()
    db.commit()


def _redirect_allowed(uri: str) -> bool:
    parsed = urlparse(uri)
    host = (parsed.hostname or "").lower()
    if parsed.scheme == "http":
        return host in ("localhost", "127.0.0.1", "::1")
    allowed = {h.strip().lower() for h in settings.MCP_REDIRECT_HOSTS.split(",") if h.strip()}
    return parsed.scheme == "https" and host in allowed


def _take(db: Session, kind: str, secret: str, client_id: str | None = None) -> McpToken | None:
    query = db.query(McpToken).filter(McpToken.kind == kind, McpToken.token_hash == _hash(secret))
    if client_id is not None:
        query = query.filter(McpToken.client_id == client_id)
    row = query.first()
    if row is None:
        return None
    if row.expires_at <= now_utc():
        db.delete(row)
        db.commit()
        return None
    return row


def _active_user(db: Session, user_id: int) -> bool:
    user = db.get(User, user_id)
    return bool(user and user.is_active)


class MontyOAuthProvider:
    """Implements mcp.server.auth.provider.OAuthAuthorizationServerProvider."""

    # --- clients -----------------------------------------------------------------------------

    async def get_client(self, client_id: str) -> OAuthClientInformationFull | None:
        with SessionLocal() as db:
            row = db.get(McpClient, client_id)
            return OAuthClientInformationFull.model_validate(row.info) if row else None

    async def register_client(self, client_info: OAuthClientInformationFull) -> None:
        bad = [str(u) for u in client_info.redirect_uris or [] if not _redirect_allowed(str(u))]
        if bad:
            raise RegistrationError("invalid_redirect_uri", f"Redirect not allowed: {', '.join(bad)}")
        with SessionLocal() as db:
            db.add(McpClient(client_id=client_info.client_id, info=client_info.model_dump(mode="json")))
            db.commit()

    # --- authorization ---------------------------------------------------------------------------

    async def authorize(self, client: OAuthClientInformationFull, params: AuthorizationParams) -> str:
        """Park the request in a signed token and send the person to our login page."""
        request = {
            "client_id": client.client_id,
            "client_name": client.client_name or "",
            "redirect_uri": str(params.redirect_uri),
            "explicit": params.redirect_uri_provided_explicitly,
            "challenge": params.code_challenge,
            "state": params.state,
            "scopes": params.scopes or [],
            "resource": params.resource,
            "exp": int(time.time() + LOGIN_REQUEST_TTL.total_seconds()),
            "aud": "mcp-login",
        }
        token = jwt.encode(request, settings.JWT_SECRET_KEY, algorithm="HS256")
        return f"{settings.PUBLIC_API_URL.rstrip('/')}/mcp/login?{urlencode({'request': token})}"

    async def load_authorization_code(self, client: OAuthClientInformationFull, authorization_code: str):
        with SessionLocal() as db:
            row = _take(db, "code", authorization_code, client.client_id)
            if row is None:
                return None
            return AuthorizationCode(
                code=authorization_code,
                scopes=row.scopes,
                expires_at=_epoch(row.expires_at),
                client_id=row.client_id,
                code_challenge=row.data["challenge"],
                redirect_uri=row.data["redirect_uri"],
                redirect_uri_provided_explicitly=row.data["explicit"],
                resource=row.data.get("resource"),
                subject=str(row.user_id),
            )

    async def exchange_authorization_code(self, client: OAuthClientInformationFull, authorization_code: AuthorizationCode) -> OAuthToken:
        with SessionLocal() as db:
            row = _take(db, "code", authorization_code.code, client.client_id)
            if row is None:
                raise TokenError("invalid_grant", "Authorization code is gone")
            user_id = row.user_id
            db.delete(row)  # single use
            return _issue_pair(db, user_id, client.client_id, authorization_code.scopes, authorization_code.resource)

    # --- refresh -----------------------------------------------------------------------------

    async def load_refresh_token(self, client: OAuthClientInformationFull, refresh_token: str):
        with SessionLocal() as db:
            row = _take(db, "refresh", refresh_token, client.client_id)
            if row is None or not _active_user(db, row.user_id):
                return None
            return RefreshToken(token=refresh_token, client_id=row.client_id, scopes=row.scopes,
                                expires_at=_epoch(row.expires_at), resource=row.data.get("resource"),
                                subject=str(row.user_id))

    async def exchange_refresh_token(self, client: OAuthClientInformationFull, refresh_token: RefreshToken, scopes: list[str]) -> OAuthToken:
        with SessionLocal() as db:
            row = _take(db, "refresh", refresh_token.token, client.client_id)
            if row is None:
                raise TokenError("invalid_grant", "Refresh token is gone")
            user_id = row.user_id
            db.delete(row)  # rotation: a refresh token works once
            return _issue_pair(db, user_id, client.client_id, scopes or refresh_token.scopes, refresh_token.resource)

    # --- access ------------------------------------------------------------------------------

    async def load_access_token(self, token: str) -> AccessToken | None:
        with SessionLocal() as db:
            row = _take(db, "access", token)
            if row is None or not _active_user(db, row.user_id):
                return None
            return AccessToken(token=token, client_id=row.client_id, scopes=row.scopes,
                               expires_at=_epoch(row.expires_at), resource=row.data.get("resource"),
                               subject=str(row.user_id))

    async def revoke_token(self, token: AccessToken | RefreshToken) -> None:
        with SessionLocal() as db:
            db.query(McpToken).filter(McpToken.token_hash == _hash(token.token)).delete()
            db.commit()


def _epoch(naive_utc: datetime) -> int:
    return int((naive_utc - datetime(1970, 1, 1)).total_seconds())


def _issue_pair(db: Session, user_id: int, client_id: str, scopes: list[str], resource: str | None) -> OAuthToken:
    access, refresh = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    now = now_utc()
    data = {"resource": resource}
    db.add_all([
        McpToken(kind="access", token_hash=_hash(access), user_id=user_id, client_id=client_id,
                 scopes=scopes, data=data, expires_at=now + ACCESS_TTL),
        McpToken(kind="refresh", token_hash=_hash(refresh), user_id=user_id, client_id=client_id,
                 scopes=scopes, data=data, expires_at=now + REFRESH_TTL),
    ])
    # Drop what has expired while we are here, so the table doesn't grow forever.
    db.query(McpToken).filter(McpToken.expires_at <= now).delete()
    db.commit()
    return OAuthToken(access_token=access, token_type="Bearer", expires_in=int(ACCESS_TTL.total_seconds()),
                      refresh_token=refresh, scope=" ".join(scopes) or None)


# --- the login page's server side -------------------------------------------------------------

class LoginError(Exception):
    pass


def read_login_request(token: str) -> dict:
    try:
        return jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=["HS256"], audience="mcp-login")
    except JWTError as exc:
        raise LoginError("Ссылка устарела. Начните подключение в Claude заново.") from exc


def complete_login(db: Session, request: dict, link_code: str) -> str:
    """Link code → authorization code; returns where to send the browser back to Claude."""
    row = _take(db, "link", normalize_link_code(link_code))
    if row is None:
        raise LoginError("Код не подошёл или устарел. Получите новый в Монти → Настройки → Claude.")
    if not _active_user(db, row.user_id):
        raise LoginError("Этот пользователь отключён.")
    user_id = row.user_id
    db.delete(row)  # single use
    code = secrets.token_urlsafe(32)
    db.add(McpToken(
        kind="code", token_hash=_hash(code), user_id=user_id, client_id=request["client_id"],
        scopes=request["scopes"], expires_at=now_utc() + CODE_TTL,
        data={k: request[k] for k in ("redirect_uri", "explicit", "challenge", "resource")},
    ))
    db.commit()
    return construct_redirect_uri(request["redirect_uri"], code=code, state=request["state"])
