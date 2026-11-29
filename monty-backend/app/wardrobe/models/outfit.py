"""An outfit ("лук"): a named, ordered set of the owner's items."""

from sqlalchemy import Column, DateTime, ForeignKey, Index, Integer, String, UniqueConstraint
from sqlalchemy.orm import relationship

from app.core.clock import now_utc
from app.core.config import Base


class WardrobeOutfit(Base):
    __tablename__ = "wardrobe_outfits"
    __table_args__ = (
        Index("ix_wardrobe_outfits_owner_created", "household_id", "owner_user_id", "created_at"),
    )

    id = Column(Integer, primary_key=True)
    household_id = Column(Integer, nullable=False, index=True)
    owner_user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    created_at = Column(DateTime, nullable=False, default=now_utc)
    updated_at = Column(DateTime, nullable=False, default=now_utc, onupdate=now_utc)

    links = relationship(
        "WardrobeOutfitItem",
        order_by="WardrobeOutfitItem.position",
        cascade="all, delete-orphan",
        back_populates="outfit",
    )


class WardrobeOutfitItem(Base):
    __tablename__ = "wardrobe_outfit_items"
    __table_args__ = (UniqueConstraint("outfit_id", "item_id", name="uq_wardrobe_outfit_item"),)

    id = Column(Integer, primary_key=True)
    outfit_id = Column(Integer, ForeignKey("wardrobe_outfits.id", ondelete="CASCADE"), nullable=False, index=True)
    item_id = Column(Integer, ForeignKey("wardrobe_items.id", ondelete="CASCADE"), nullable=False, index=True)
    position = Column(Integer, nullable=False, default=0)

    outfit = relationship("WardrobeOutfit", back_populates="links")
    item = relationship("WardrobeItem")
