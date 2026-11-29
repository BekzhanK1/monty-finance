"""Wardrobe enums and limits — the one place their values live."""

from enum import Enum


class ItemCategory(str, Enum):
    TOP = "top"
    BOTTOM = "bottom"
    DRESS = "dress"
    OUTERWEAR = "outerwear"
    SHOES = "shoes"
    BAG = "bag"
    ACCESSORY = "accessory"
    OTHER = "other"


class ItemColor(str, Enum):
    BLACK = "black"
    WHITE = "white"
    GRAY = "gray"
    BEIGE = "beige"
    BROWN = "brown"
    RED = "red"
    PINK = "pink"
    ORANGE = "orange"
    YELLOW = "yellow"
    GREEN = "green"
    BLUE = "blue"
    NAVY = "navy"
    PURPLE = "purple"
    MULTICOLOR = "multicolor"


class Season(str, Enum):
    SPRING = "spring"
    SUMMER = "summer"
    AUTUMN = "autumn"
    WINTER = "winter"


MAX_PHOTO_BYTES = 5 * 1024 * 1024
MAX_OUTFIT_ITEMS = 12
MAX_LIST_LIMIT = 500
DEFAULT_LIST_LIMIT = 200

# Paid vision calls per user per hour.
TAG_SUGGESTIONS_PER_HOUR = 30
