"""Run Alembic migrations on startup."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect

from app.core.config import engine

BACKEND_ROOT = Path(__file__).resolve().parents[2]


def _alembic_config() -> Config:
    cfg = Config(str(BACKEND_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_ROOT / "migrations"))
    cfg.attributes["skip_logging_config"] = True
    return cfg


def _is_legacy_database() -> bool:
    insp = inspect(engine)
    return insp.has_table("users") and not insp.has_table("alembic_version")


def run_migrations() -> None:
    # Databases from the create_all era (no alembic_version) were brought to the baseline by
    # bootstrap helpers that went away with Food; production passed that step long ago.
    if _is_legacy_database():
        raise RuntimeError(
            "Database predates Alembic (no alembic_version table). Upgrade it with a release "
            "before 2026-12-19, which still carries the legacy bootstrap, then start this one."
        )
    command.upgrade(_alembic_config(), "head")
