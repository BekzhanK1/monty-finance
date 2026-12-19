from datetime import datetime

from sqlalchemy import JSON, Column, DateTime, ForeignKey, Index, Integer, String

from app.core.config import Base


class McpClient(Base):
    """An OAuth client that registered itself (Dynamic Client Registration): claude.ai, Claude Code."""

    __tablename__ = "mcp_clients"

    client_id = Column(String(64), primary_key=True)
    info = Column(JSON, nullable=False)  # OAuthClientInformationFull as JSON
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class McpToken(Base):
    """Every secret of the flow, stored only as a SHA-256 hash.

    kind: `link` — the one-time code shown in the Mini App that ties a login to a person;
    `code` — OAuth authorization code; `access` / `refresh` — what Claude holds.
    """

    __tablename__ = "mcp_tokens"

    id = Column(Integer, primary_key=True)
    kind = Column(String(16), nullable=False)
    token_hash = Column(String(64), nullable=False, unique=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    client_id = Column(String(64), nullable=True)
    scopes = Column(JSON, nullable=False, default=list)
    data = Column(JSON, nullable=False, default=dict)
    expires_at = Column(DateTime, nullable=False)  # naive UTC
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (Index("ix_mcp_tokens_user_kind", "user_id", "kind"),)
