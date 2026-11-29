"""Outfit rules: an outfit only holds the owner's own items, in the order given."""

from sqlalchemy.orm import Session, selectinload

from app.core.errors import NotFoundError
from app.wardrobe.constants import DEFAULT_LIST_LIMIT
from app.wardrobe.models import WardrobeItem, WardrobeOutfit, WardrobeOutfitItem
from app.wardrobe.schemas import OutfitCreate, OutfitUpdate


class OutfitNotFoundError(NotFoundError):
    def __init__(self):
        super().__init__("Лук не найден")


class OutfitItemsNotFoundError(NotFoundError):
    def __init__(self):
        super().__init__("Некоторых вещей нет в вашем гардеробе")


def _owned(db: Session, *, household_id: int, user_id: int):
    return (db.query(WardrobeOutfit)
            .filter(WardrobeOutfit.household_id == household_id, WardrobeOutfit.owner_user_id == user_id)
            .options(selectinload(WardrobeOutfit.links).selectinload(WardrobeOutfitItem.item)))


def list_outfits(db: Session, *, household_id: int, user_id: int,
                 limit: int = DEFAULT_LIST_LIMIT) -> list[WardrobeOutfit]:
    return (_owned(db, household_id=household_id, user_id=user_id)
            .order_by(WardrobeOutfit.created_at.desc(), WardrobeOutfit.id.desc())
            .limit(limit).all())


def get_outfit(db: Session, *, household_id: int, user_id: int, outfit_id: int) -> WardrobeOutfit:
    outfit = (_owned(db, household_id=household_id, user_id=user_id)
              .filter(WardrobeOutfit.id == outfit_id).first())
    if outfit is None:
        raise OutfitNotFoundError()
    return outfit


def _set_items(db: Session, outfit: WardrobeOutfit, *, household_id: int, user_id: int,
               item_ids: list[int]) -> None:
    found = {i.id for i in db.query(WardrobeItem.id).filter(
        WardrobeItem.id.in_(item_ids), WardrobeItem.household_id == household_id,
        WardrobeItem.owner_user_id == user_id)}
    if found != set(item_ids):
        raise OutfitItemsNotFoundError()
    outfit.links.clear()
    db.flush()
    outfit.links.extend(WardrobeOutfitItem(item_id=item_id, position=pos) for pos, item_id in enumerate(item_ids))


def create_outfit(db: Session, *, household_id: int, user_id: int, data: OutfitCreate) -> WardrobeOutfit:
    outfit = WardrobeOutfit(household_id=household_id, owner_user_id=user_id, name=data.name.strip())
    _set_items(db, outfit, household_id=household_id, user_id=user_id, item_ids=data.item_ids)
    db.add(outfit)
    db.flush()
    return outfit


def update_outfit(db: Session, *, household_id: int, user_id: int, outfit_id: int,
                  data: OutfitUpdate) -> WardrobeOutfit:
    outfit = get_outfit(db, household_id=household_id, user_id=user_id, outfit_id=outfit_id)
    if data.name is not None:
        outfit.name = data.name.strip()
    if data.item_ids is not None:
        _set_items(db, outfit, household_id=household_id, user_id=user_id, item_ids=data.item_ids)
    db.flush()
    return outfit


def delete_outfit(db: Session, *, household_id: int, user_id: int, outfit_id: int) -> None:
    db.delete(get_outfit(db, household_id=household_id, user_id=user_id, outfit_id=outfit_id))
    db.flush()
