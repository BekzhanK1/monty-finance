"""Login: Telegram Mini App initData check, dev login and JWT issue/verify."""

import hashlib
import hmac
import json
import logging
import time
from datetime import datetime, timedelta
from typing import Optional
from urllib.parse import parse_qsl

from app.core.config import settings
from app.finance.models import User
from app.food.models._constants import MVP_HOUSEHOLD_ID
from jose import JWTError, jwt
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

# How old a signed initData may be. The app logs in when it opens, so a day is plenty.
TELEGRAM_AUTH_MAX_AGE_SECONDS = 24 * 3600
# Tolerated difference between Telegram's clock and ours for auth_date in the future.
TELEGRAM_AUTH_CLOCK_SKEW_SECONDS = 60


def _telegram_signature(fields: dict[str, str], bot_token: str) -> str:
    """HMAC from https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app"""
    check_string = "\n".join(f"{key}={value}" for key, value in sorted(fields.items()))
    secret = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    return hmac.new(secret, check_string.encode(), hashlib.sha256).hexdigest()


def _is_fresh(auth_date: str, now: float) -> bool:
    try:
        age = now - int(auth_date)
    except ValueError:
        return False
    return -TELEGRAM_AUTH_CLOCK_SKEW_SECONDS <= age <= TELEGRAM_AUTH_MAX_AGE_SECONDS


def validate_telegram_auth(init_data: str, *, bot_token: str, now: float) -> Optional[dict]:
    """Returns the Telegram user from initData only if Telegram signed it recently."""
    if not bot_token or not init_data:
        return None
    fields = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = fields.pop("hash", "")
    expected_hash = _telegram_signature(fields, bot_token)
    if not hmac.compare_digest(received_hash, expected_hash):
        logger.info("telegram auth rejected: bad signature")
        return None
    if not _is_fresh(fields.get("auth_date", ""), now):
        logger.info("telegram auth rejected: stale auth_date")
        return None
    try:
        user = json.loads(fields["user"])
        return {"telegram_id": int(user["id"]), "first_name": user.get("first_name") or "User"}
    except (KeyError, TypeError, ValueError):
        logger.info("telegram auth rejected: no user in signed data")
        return None


def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(
        to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM
    )
    return encoded_jwt


def verify_token(token: str) -> Optional[dict]:
    try:
        payload = jwt.decode(
            token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM]
        )
        return payload
    except JWTError:
        return None


def _token_response(user: User) -> dict:
    access_token = create_access_token({"sub": str(user.id), "telegram_id": user.telegram_id})
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user_id": user.id,
        "first_name": user.first_name,
    }


def authenticate_dev_user(db: Session, user_id: int) -> Optional[dict]:
    if not settings.ENABLE_DEV_AUTH:
        return None

    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        return None

    return _token_response(user)


def authenticate_telegram_user(db: Session, init_data: str) -> Optional[dict]:
    """Logs in an allowlisted user from Telegram-signed initData; None means 403."""
    telegram_data = validate_telegram_auth(
        init_data, bot_token=settings.TELEGRAM_BOT_TOKEN, now=time.time()
    )
    if telegram_data is None:
        return None

    telegram_id = telegram_data["telegram_id"]
    if telegram_id not in settings.allowed_telegram_ids:
        logger.info("telegram auth rejected: telegram_id=%s not allowed", telegram_id)
        return None

    user = db.query(User).filter(User.telegram_id == telegram_id).first()

    if not user:
        user = User(
            telegram_id=telegram_id,
            first_name=telegram_data["first_name"],
            is_active=True,
            household_id=MVP_HOUSEHOLD_ID,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    else:
        user.first_name = telegram_data["first_name"]
        user.is_active = True
        if user.household_id is None:
            user.household_id = MVP_HOUSEHOLD_ID
        db.commit()

    return _token_response(user)
