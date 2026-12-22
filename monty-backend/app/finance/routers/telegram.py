import hmac
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Header, HTTPException, status

from app.core.config import settings
from app.finance.services import telegram_statements

router = APIRouter(tags=["Telegram"], include_in_schema=False)


@router.post(telegram_statements.WEBHOOK_PATH)
def telegram_webhook(
    update: dict,
    background: BackgroundTasks,
    x_telegram_bot_api_secret_token: Optional[str] = Header(None),
):
    if not settings.TELEGRAM_BOT_TOKEN or not hmac.compare_digest(
        (x_telegram_bot_api_secret_token or "").encode(), telegram_statements.webhook_secret().encode()
    ):
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Forbidden")
    # Answer at once: Telegram repeats an update that takes long.
    background.add_task(telegram_statements.handle_update, update)
    return {"ok": True}
