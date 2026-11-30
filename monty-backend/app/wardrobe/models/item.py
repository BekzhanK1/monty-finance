"""A clothing item: one photo plus tags. Owned by one user inside a household."""

from sqlalchemy import JSON, Column, DateTime, ForeignKey, Index, Integer, String

from app.core.clock import now_utc
from app.core.config import Base
from app.wardrobe.constants import CutoutState, ItemCategory


class WardrobeItem(Base):
    __tablename__ = "wardrobe_items"
    __table_args__ = (
        Index("ix_wardrobe_items_owner_created", "household_id", "owner_user_id", "created_at"),
    )

    id = Column(Integer, primary_key=True)
    household_id = Column(Integer, nullable=False, index=True)
    owner_user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    # What clients see: the cut-out PNG when cutout_state is DONE, otherwise the original.
    photo_filename = Column(String(64), nullable=False)
    original_filename = Column(String(64), nullable=False)
    cutout_state = Column(String(10), nullable=False, default=CutoutState.PENDING.value, index=True)
    name = Column(String(100), nullable=True)
    category = Column(String(20), nullable=False, default=ItemCategory.OTHER.value)
    color = Column(String(20), nullable=True)
    seasons = Column(JSON, nullable=False, default=list)
    brand = Column(String(60), nullable=True)
    created_at = Column(DateTime, nullable=False, default=now_utc)
    updated_at = Column(DateTime, nullable=False, default=now_utc, onupdate=now_utc)

    @property
    def photo_version(self) -> str:
        """Changes whenever the photo file is replaced, so clients can drop cached copies."""
        return self.photo_filename.split(".", 1)[0]
