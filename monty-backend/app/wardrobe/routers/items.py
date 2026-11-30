"""Wardrobe items: upload a photo, cut out its background, get AI tag suggestions, confirm tags."""

from collections.abc import Callable
from typing import TypeVar

from fastapi import APIRouter, Depends, File, Query, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import get_db
from app.core.errors import InvalidInputError, RateLimitedError
from app.core.rate_limit import RateLimiter
from app.wardrobe.constants import DEFAULT_LIST_LIMIT, MAX_LIST_LIMIT, MAX_PHOTO_BYTES
from app.wardrobe.deps import Owner, get_cutout_enabled, get_owner, get_photo_store, get_tag_limiter, get_tagger
from app.wardrobe.schemas import CutoutUpdate, ItemResponse, ItemUpdate, TagSuggestion
from app.wardrobe.services import items
from app.wardrobe.services.cutout import rotate_clockwise
from app.wardrobe.services.photos import PhotoStore, media_type
from app.wardrobe.services.tagging import Tagger

router = APIRouter(prefix="/items")

T = TypeVar("T")


def _read_photo(photo: UploadFile) -> bytes:
    data = photo.file.read(MAX_PHOTO_BYTES + 1)
    if len(data) > MAX_PHOTO_BYTES:
        raise InvalidInputError("Фото больше 5 МБ.")
    if not data:
        raise InvalidInputError("Пустой файл.")
    return data


def _commit_or_drop(db: Session, store: PhotoStore, new_files: list[str], write: Callable[[], T]) -> T:
    """Run the DB write and commit; if anything fails, delete the files written for it."""
    committed = False
    try:
        result = write()
        db.commit()
        committed = True
    finally:
        if not committed:
            for name in new_files:
                store.delete(name)
    return result


@router.get("", response_model=list[ItemResponse])
def list_items(limit: int = Query(DEFAULT_LIST_LIMIT, ge=1, le=MAX_LIST_LIMIT),
               owner: Owner = Depends(get_owner), db: Session = Depends(get_db)):
    return items.list_items(db, household_id=owner.household_id, user_id=owner.user_id, limit=limit)


@router.post("", response_model=ItemResponse, status_code=status.HTTP_201_CREATED)
def create_item(photo: UploadFile = File(...), owner: Owner = Depends(get_owner),
                db: Session = Depends(get_db), store: PhotoStore = Depends(get_photo_store),
                cutout: bool = Depends(get_cutout_enabled)):
    filename = store.save(_read_photo(photo))
    return _commit_or_drop(db, store, [filename], lambda: items.create_item(
        db, household_id=owner.household_id, user_id=owner.user_id, photo_filename=filename, cutout=cutout))


@router.post("/{item_id}/rotate", response_model=ItemResponse)
def rotate_photo(item_id: int, owner: Owner = Depends(get_owner), db: Session = Depends(get_db),
                 store: PhotoStore = Depends(get_photo_store)):
    """Turn the photo a quarter clockwise — both the original and the cut-out, so they stay in sync."""
    item = items.get_item(db, household_id=owner.household_id, user_id=owner.user_id, item_id=item_id)
    original = store.save(rotate_clockwise(store.read(item.original_filename)))
    new_files = [original]
    photo = original
    if item.photo_filename != item.original_filename:
        photo = store.save(rotate_clockwise(store.read(item.photo_filename)))
        new_files.append(photo)
    unused = _commit_or_drop(db, store, new_files, lambda: items.swap_photos(db, item, original=original, photo=photo))
    for name in unused:
        store.delete(name)
    return item


@router.post("/{item_id}/cutout", response_model=ItemResponse)
def set_cutout(item_id: int, data: CutoutUpdate, owner: Owner = Depends(get_owner), db: Session = Depends(get_db),
               store: PhotoStore = Depends(get_photo_store), cutout: bool = Depends(get_cutout_enabled)):
    """Queue background removal again (also for photos uploaded before it existed) or show the original."""
    if data.enabled and not cutout:
        raise InvalidInputError("Вырезание фона выключено на сервере.")
    item, unused = items.set_cutout(db, household_id=owner.household_id, user_id=owner.user_id,
                                    item_id=item_id, enabled=data.enabled)
    db.commit()
    for name in unused:
        store.delete(name)
    return item


@router.patch("/{item_id}", response_model=ItemResponse)
def update_item(item_id: int, data: ItemUpdate, owner: Owner = Depends(get_owner), db: Session = Depends(get_db)):
    item = items.update_item(db, household_id=owner.household_id, user_id=owner.user_id,
                             item_id=item_id, data=data)
    db.commit()
    return item


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(item_id: int, owner: Owner = Depends(get_owner), db: Session = Depends(get_db),
                store: PhotoStore = Depends(get_photo_store)):
    files = items.delete_item(db, household_id=owner.household_id, user_id=owner.user_id, item_id=item_id)
    db.commit()
    for name in files:
        store.delete(name)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{item_id}/photo", response_class=Response,
            responses={200: {"content": {"image/jpeg": {}, "image/png": {}, "image/webp": {}}}})
def get_photo(item_id: int, owner: Owner = Depends(get_owner), db: Session = Depends(get_db),
              store: PhotoStore = Depends(get_photo_store)):
    # Clients add `?v=<photo_version>` to bust their HTTP cache; FastAPI ignores it here.
    item = items.get_item(db, household_id=owner.household_id, user_id=owner.user_id, item_id=item_id)
    return Response(content=store.read(item.photo_filename), media_type=media_type(item.photo_filename),
                    headers={"Cache-Control": "private, max-age=86400"})


@router.post("/{item_id}/suggest-tags", response_model=TagSuggestion)
def suggest_tags(item_id: int, owner: Owner = Depends(get_owner), db: Session = Depends(get_db),
                 store: PhotoStore = Depends(get_photo_store), tagger: Tagger = Depends(get_tagger),
                 limiter: RateLimiter = Depends(get_tag_limiter)):
    """Read-only: returns a guess for the client to confirm. Nothing is written to the DB,
    so the vision call never runs inside a write transaction. The model sees the original photo."""
    filename = items.get_item(db, household_id=owner.household_id, user_id=owner.user_id,
                              item_id=item_id).original_filename
    if not limiter.allow(owner.user_id):
        raise RateLimitedError("Слишком много распознаваний. Попробуйте через час.")
    return tagger(store.read(filename), media_type=media_type(filename))
