"""Outfits ("луки"): named sets of the owner's items."""

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.config import get_db
from app.wardrobe.deps import Owner, get_owner
from app.wardrobe.models import WardrobeOutfit
from app.wardrobe.schemas import ItemResponse, OutfitCreate, OutfitResponse, OutfitUpdate
from app.wardrobe.services import outfits

router = APIRouter(prefix="/outfits")


def _response(outfit: WardrobeOutfit) -> OutfitResponse:
    return OutfitResponse(
        id=outfit.id, name=outfit.name, created_at=outfit.created_at, updated_at=outfit.updated_at,
        items=[ItemResponse.model_validate(link.item) for link in outfit.links],
    )


@router.get("", response_model=list[OutfitResponse])
def list_outfits(owner: Owner = Depends(get_owner), db: Session = Depends(get_db)):
    return [_response(o) for o in outfits.list_outfits(db, household_id=owner.household_id, user_id=owner.user_id)]


@router.post("", response_model=OutfitResponse, status_code=status.HTTP_201_CREATED)
def create_outfit(data: OutfitCreate, owner: Owner = Depends(get_owner), db: Session = Depends(get_db)):
    outfit = outfits.create_outfit(db, household_id=owner.household_id, user_id=owner.user_id, data=data)
    db.commit()
    db.refresh(outfit)
    return _response(outfit)


@router.patch("/{outfit_id}", response_model=OutfitResponse)
def update_outfit(outfit_id: int, data: OutfitUpdate, owner: Owner = Depends(get_owner),
                  db: Session = Depends(get_db)):
    outfit = outfits.update_outfit(db, household_id=owner.household_id, user_id=owner.user_id,
                                   outfit_id=outfit_id, data=data)
    db.commit()
    db.refresh(outfit)
    return _response(outfit)


@router.delete("/{outfit_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_outfit(outfit_id: int, owner: Owner = Depends(get_owner), db: Session = Depends(get_db)):
    outfits.delete_outfit(db, household_id=owner.household_id, user_id=owner.user_id, outfit_id=outfit_id)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
