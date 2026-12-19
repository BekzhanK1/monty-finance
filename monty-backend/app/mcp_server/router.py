"""Mini App side of the connector: get a link code, see whether Claude is connected, disconnect."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.config import get_db, settings
from app.finance.models import User
from app.mcp_server.oauth import connected_clients, disconnect_all, issue_link_code
from app.middleware.auth import get_current_user

router = APIRouter(prefix="/claude", tags=["Claude connector"])


@router.get("")
def connector_status(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return {
        "server_url": f"{settings.PUBLIC_API_URL.rstrip('/')}/mcp",
        "connected_clients": connected_clients(db, current_user.id),
    }


@router.post("/link-code")
def new_link_code(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    code, expires_at = issue_link_code(db, current_user.id)
    return {"code": code, "expires_at": expires_at.isoformat() + "Z"}


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def disconnect(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Revokes every token this person gave to any Claude: the next request from it gets 401."""
    disconnect_all(db, current_user.id)
