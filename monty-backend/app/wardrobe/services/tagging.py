"""AI tag suggestions for a clothing photo (OpenAI vision).

The model only suggests; values outside our enums are dropped, and nothing is saved here.
"""

import base64
import json
import logging
from typing import Protocol

from openai import OpenAI
from app.core.errors import ExternalServiceError
from app.wardrobe.constants import ItemCategory, ItemColor, Season
from app.wardrobe.schemas import TagSuggestion

logger = logging.getLogger(__name__)

VISION_MODEL = "gpt-4o-mini"
MAX_NAME_LENGTH = 100

_PROMPT = f"""Ты помогаешь вести гардероб. На фото — одна вещь одежды, обуви или аксессуар.
Верни JSON с полями:
- "name": короткое название по-русски, 1–4 слова (например «Белая льняная рубашка»);
- "category": одно из {[c.value for c in ItemCategory]};
- "color": основной цвет, одно из {[c.value for c in ItemColor]};
- "seasons": список из {[s.value for s in Season]} — когда это обычно носят.
Если на фото нет одежды, верни {{"name": null, "category": null, "color": null, "seasons": []}}."""


class Tagger(Protocol):
    def __call__(self, image: bytes, *, media_type: str) -> TagSuggestion: ...


def parse_suggestion(raw: str) -> TagSuggestion:
    """Keep only values we understand; a bad field is dropped, not fatal."""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return TagSuggestion()
    if not isinstance(data, dict):
        return TagSuggestion()
    return TagSuggestion(
        name=_name(data.get("name")),
        category=_enum_or_none(ItemCategory, data.get("category")),
        color=_enum_or_none(ItemColor, data.get("color")),
        seasons=_seasons(data.get("seasons")),
    )


def _name(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    return value.strip()[:MAX_NAME_LENGTH] or None


def _enum_or_none(enum: type, value: object):
    try:
        return enum(value)
    except ValueError:
        return None


def _seasons(value: object) -> list[Season]:
    if not isinstance(value, list):
        return []
    return list(dict.fromkeys(s for s in (_enum_or_none(Season, v) for v in value) if s))


class OpenAITagger:
    def __init__(self, client: OpenAI):
        self._client = client

    def __call__(self, image: bytes, *, media_type: str) -> TagSuggestion:
        data_url = f"data:{media_type};base64,{base64.b64encode(image).decode()}"
        try:
            response = self._client.chat.completions.create(
                model=VISION_MODEL,
                messages=[{"role": "user", "content": [
                    {"type": "text", "text": _PROMPT},
                    {"type": "image_url", "image_url": {"url": data_url, "detail": "low"}},
                ]}],
                max_tokens=200,
                temperature=0,
                response_format={"type": "json_object"},
            )
        except Exception as exc:
            logger.exception("wardrobe tagging failed image_bytes=%d", len(image))
            raise ExternalServiceError("Не получилось распознать вещь. Заполните поля вручную.") from exc
        return parse_suggestion(response.choices[0].message.content or "")
