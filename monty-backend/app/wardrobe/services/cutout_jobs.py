"""The cutout queue: items in PENDING get their background removed one at a time.

The queue is the `cutout_state` column, so it survives restarts and covers photos uploaded
before cutouts existed. This runs outside a request, so it opens and commits its own sessions.
"""

import logging
from collections.abc import Callable

from sqlalchemy.orm import Session

from app.wardrobe.constants import CutoutState
from app.wardrobe.models import WardrobeItem
from app.wardrobe.services.cutout import Cutter
from app.wardrobe.services.photos import PhotoStore

logger = logging.getLogger(__name__)

# Items per scheduler tick, so one tick never runs for long.
BATCH = 5


def process_next(session_factory: Callable[[], Session], *, store: PhotoStore, cutter: Cutter) -> bool:
    """Cut out the oldest pending item. Returns False when the queue is empty."""
    with session_factory() as db:
        item = (db.query(WardrobeItem).filter(WardrobeItem.cutout_state == CutoutState.PENDING.value)
                .order_by(WardrobeItem.id).first())
        if item is None:
            return False
        item_id, original = item.id, item.original_filename
    try:
        cutout_name = store.save(cutter(store.read(original)))
    except Exception:
        logger.exception("wardrobe cutout failed item_id=%d", item_id)
        _finish(session_factory, item_id, original, state=CutoutState.FAILED, photo=None, store=store)
        return True
    _finish(session_factory, item_id, original, state=CutoutState.DONE, photo=cutout_name, store=store)
    return True


def _finish(session_factory: Callable[[], Session], item_id: int, original: str, *,
            state: CutoutState, photo: str | None, store: PhotoStore) -> None:
    """Store the result unless the item changed meanwhile (deleted, rotated, cutout turned off)."""
    with session_factory() as db:
        item = db.get(WardrobeItem, item_id)
        stale = (item is None or item.original_filename != original
                 or item.cutout_state != CutoutState.PENDING.value)
        if stale:
            if photo:
                store.delete(photo)
            return
        previous = item.photo_filename
        current = photo or item.original_filename
        item.cutout_state = state.value
        item.photo_filename = current
        db.commit()
    if previous not in (original, current):
        store.delete(previous)


def drain(session_factory: Callable[[], Session], *, store: PhotoStore, cutter: Cutter, limit: int = BATCH) -> int:
    done = 0
    while done < limit and process_next(session_factory, store=store, cutter=cutter):
        done += 1
    return done
