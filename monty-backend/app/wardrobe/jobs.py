"""Scheduler wiring for wardrobe background work."""

import logging
from pathlib import Path

from apscheduler.schedulers.base import BaseScheduler

from app.core.config import SessionLocal, settings
from app.wardrobe.services.cutout import OnnxCutter
from app.wardrobe.services.cutout_jobs import drain
from app.wardrobe.services.photos import PhotoStore

logger = logging.getLogger(__name__)

CUTOUT_JOB_ID = "wardrobe-cutout"
CUTOUT_INTERVAL_SECONDS = 5


def register_jobs(scheduler: BaseScheduler) -> None:
    if not settings.WARDROBE_CUTOUT_ENABLED:
        logger.info("wardrobe cutout disabled")
        return
    media = Path(settings.MEDIA_DIR)
    store = PhotoStore(media / "wardrobe")
    cutter = OnnxCutter(media / "models")
    scheduler.add_job(
        drain, "interval", seconds=CUTOUT_INTERVAL_SECONDS, id=CUTOUT_JOB_ID, replace_existing=True,
        max_instances=1, coalesce=True, args=[SessionLocal], kwargs={"store": store, "cutter": cutter},
    )
