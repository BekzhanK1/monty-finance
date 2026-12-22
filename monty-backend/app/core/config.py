import json
from datetime import date
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    STAGE: str = "PROD"
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/monty"
    DEV_DATABASE_URL: str = "sqlite:///./monty_dev.db"
    
    JWT_SECRET_KEY: str = "your-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60 * 24 * 7
    
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_CHAT_ID: str = ""
    OPENAI_API_KEY: str = ""

    ALLOWED_TELEGRAM_IDS: str = "[]"

    # Off until the family uses them: no Telegram notifications are sent or scheduled (summaries,
    # per-transaction messages). The frontend hides them via src/lib/features.ts.
    NOTIFICATIONS_ENABLED: bool = False

    # Card operations before this local day were typed in by hand: statement import ignores them.
    STATEMENT_IMPORT_SINCE: date = date(2026, 12, 23)

    ENABLE_DEV_AUTH: bool = False
    DEV_AUTH_USER_ID: int = 1

    SIRI_BASIC_AUTH_USERNAME: str = ""
    SIRI_BASIC_AUTH_PASSWORD: str = ""

    # Public base URL of this API: the OAuth issuer and the MCP endpoint (`{PUBLIC_API_URL}/mcp`) hang off it.
    PUBLIC_API_URL: str = "https://api.monty.bekzhan.dev"
    # The Mini App itself: buttons in bot messages open it.
    PUBLIC_APP_URL: str = "https://monty.bekzhan.dev"
    # Only these hosts (plus loopback, for Claude Code) may receive OAuth codes: a stranger's app can't
    # talk someone into typing their link code into it.
    MCP_REDIRECT_HOSTS: str = "claude.ai,claude.com"
    
    class Config:
        env_file = ".env"
        # Keys of removed features may linger in a server's .env; an unknown key must not stop the API.
        extra = "ignore"
    
    @property
    def allowed_telegram_ids(self) -> List[int]:
        try:
            return json.loads(self.ALLOWED_TELEGRAM_IDS)
        except (json.JSONDecodeError, TypeError):
            return []

settings = Settings()

if settings.STAGE == "DEV":
    engine = create_engine(settings.DEV_DATABASE_URL, connect_args={"check_same_thread": False})
else:
    engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
