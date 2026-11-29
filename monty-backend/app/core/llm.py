"""Shared OpenAI client with a bounded timeout and retries.

Finance still builds its own unbounded client in `expense_parser` (H-03); it should move here
when H-03 is fixed, not get a third copy.
"""

from openai import OpenAI

from app.core.config import settings

LLM_TIMEOUT_SECONDS = 30
LLM_MAX_RETRIES = 1

_client: OpenAI | None = None


def get_openai_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(
            api_key=settings.OPENAI_API_KEY or None,
            timeout=LLM_TIMEOUT_SECONDS,
            max_retries=LLM_MAX_RETRIES,
        )
    return _client
