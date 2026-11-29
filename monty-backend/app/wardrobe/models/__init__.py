"""Wardrobe ORM — import submodules so metadata registers all tables."""

from app.wardrobe.models.item import WardrobeItem
from app.wardrobe.models.outfit import WardrobeOutfit, WardrobeOutfitItem

__all__ = ["WardrobeItem", "WardrobeOutfit", "WardrobeOutfitItem"]
