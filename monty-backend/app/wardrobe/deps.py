"""Wardrobe dependencies: the caller's scope, photo store and tagger are injected, never built inline."""

from dataclasses import dataclass
from pathlib import Path

from fastapi import Depends

from app.core.config import settings
from app.core.llm import get_openai_client
from app.core.rate_limit import RateLimiter
from app.finance.models import User
from app.middleware.auth import get_current_user
from app.wardrobe.constants import TAG_SUGGESTIONS_PER_HOUR
from app.wardrobe.services.photos import PhotoStore
from app.wardrobe.services.tagging import OpenAITagger, Tagger


@dataclass(frozen=True)
class Owner:
    """Who the wardrobe belongs to: always taken from the token, never from the request."""

    household_id: int
    user_id: int


def get_owner(current_user: User = Depends(get_current_user)) -> Owner:
    return Owner(household_id=current_user.household_id, user_id=current_user.id)


def get_photo_store() -> PhotoStore:
    return PhotoStore(Path(settings.MEDIA_DIR) / "wardrobe")


def get_cutout_enabled() -> bool:
    return settings.WARDROBE_CUTOUT_ENABLED


def get_tagger() -> Tagger:
    return OpenAITagger(get_openai_client())


_tag_limiter = RateLimiter(limit=TAG_SUGGESTIONS_PER_HOUR, window_seconds=3600)


def get_tag_limiter() -> RateLimiter:
    return _tag_limiter
