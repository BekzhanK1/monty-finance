"""Wardrobe items: upload a photo, get AI tag suggestions, confirm tags."""

from collections.abc import Callable
from typing import TypeVar

from fastapi import APIRouter, Depends, File, Query, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import get_db
from app.core.errors import InvalidInputError, RateLimitedError
from app.core.rate_limit import RateLimiter
from app.wardrobe.constants import DEFAULT_LIST_LIMIT, MAX_LIST_LIMIT, MAX_PHOTO_BYTES
from app.wardrobe.deps import Owner, get_owner, get_photo_store, get_tag_limiter, get_tagger
from app.wardrobe.schemas import ItemResponse, ItemUpdate, TagSuggestion
from app.wardrobe.services import items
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


def _store_and_commit(db: Session, store: PhotoStore, photo: UploadFile, write: Callable[[str], T]) -> T:
    """Save the file, run the DB write with its name and commit; drop the file if anything fails."""
    filename = store.save(_read_photo(photo))
    committed = False
    try:
        result = write(filename)
        db.commit()
        committed = True
    finally:
        if not committed:
            store.delete(filename)
    return result


@router.get("", response_model=list[ItemResponse])
def list_items(limit: int = Query(DEFAULT_LIST_LIMIT, ge=1, le=MAX_LIST_LIMIT),
               owner: Owner = Depends(get_owner), db: Session = Depends(get_db)):
    return items.list_items(db, household_id=owner.household_id, user_id=owner.user_id, limit=limit)


@router.post("", response_model=ItemResponse, status_code=status.HTTP_201_CREATED)
def create_item(photo: UploadFile = File(...), owner: Owner = Depends(get_owner),
                db: Session = Depends(get_db), store: PhotoStore = Depends(get_photo_store)):
    return _store_and_commit(db, store, photo, lambda filename: items.create_item(
        db, household_id=owner.household_id, user_id=owner.user_id, photo_filename=filename))


@router.put("/{item_id}/photo", response_model=ItemResponse)
def replace_photo(item_id: int, photo: UploadFile = File(...), owner: Owner = Depends(get_owner),
                  db: Session = Depends(get_db), store: PhotoStore = Depends(get_photo_store)):
    """Swap the photo (e.g. the client rotated it). The new file gets a new name and version."""
    item, old_filename = _store_and_commit(db, store, photo, lambda filename: items.replace_photo(
        db, household_id=owner.household_id, user_id=owner.user_id, item_id=item_id, photo_filename=filename))
    store.delete(old_filename)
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
    filename = items.delete_item(db, household_id=owner.household_id, user_id=owner.user_id, item_id=item_id)
    db.commit()
    store.delete(filename)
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
    so the vision call never runs inside a write transaction."""
    filename = items.get_item(db, household_id=owner.household_id, user_id=owner.user_id,
                              item_id=item_id).photo_filename
    if not limiter.allow(owner.user_id):
        raise RateLimitedError("Слишком много распознаваний. Попробуйте через час.")
    return tagger(store.read(filename), media_type=media_type(filename))
