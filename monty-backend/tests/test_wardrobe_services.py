import pytest

from app.core.rate_limit import RateLimiter
from app.wardrobe.services.photos import PhotoStore, detect_image_type
from app.wardrobe.services.tagging import parse_suggestion


@pytest.mark.parametrize("data,kind", [
    (b"\xff\xd8\xff\xdb....", "jpg"),
    (b"\x89PNG\r\n\x1a\n....", "png"),
    (b"RIFF\x00\x00\x00\x00WEBPVP8 ", "webp"),
    (b"GIF89a", None),
    (b"", None),
])
def test_detect_image_type_reads_magic_bytes(data, kind):
    assert detect_image_type(data) == kind


def test_photo_store_refuses_paths_outside_its_root(tmp_path):
    with pytest.raises(ValueError):
        PhotoStore(tmp_path).path("../../etc/passwd")


def test_parse_suggestion_keeps_known_values_and_drops_unknown():
    s = parse_suggestion('{"name": " Синие джинсы ", "category": "bottom", "color": "teal",'
                         ' "seasons": ["autumn", "monsoon", "autumn", "winter"]}')
    assert s.name == "Синие джинсы"
    assert s.category == "bottom"
    assert s.color is None
    assert s.seasons == ["autumn", "winter"]


@pytest.mark.parametrize("raw", ["not json", "[]", '{"name": 5, "seasons": "summer"}'])
def test_parse_suggestion_survives_garbage(raw):
    s = parse_suggestion(raw)
    assert s.name is None and s.category is None and s.seasons == []


def test_rate_limiter_frees_slots_after_window():
    now = [0.0]
    limiter = RateLimiter(limit=2, window_seconds=60, clock=lambda: now[0])
    assert [limiter.allow(1), limiter.allow(1), limiter.allow(1)] == [True, True, False]
    assert limiter.allow(2) is True
    now[0] = 60.0
    assert limiter.allow(1) is True
