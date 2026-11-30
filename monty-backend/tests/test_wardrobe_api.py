from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.core.rate_limit import RateLimiter
from app.finance.models import User
from app.wardrobe.deps import get_cutout_enabled, get_photo_store, get_tag_limiter, get_tagger
from app.wardrobe.schemas import TagSuggestion
from app.wardrobe.services.photos import PhotoStore

JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 64
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64


@pytest.fixture
def photo_dir(tmp_path):
    return tmp_path / "wardrobe"


@pytest.fixture
def store(photo_dir):
    return PhotoStore(photo_dir)


def _stored(photo_dir) -> list:
    return list(photo_dir.iterdir()) if photo_dir.exists() else []


@pytest.fixture
def tagged(client, store):
    """Client with a temp photo store and a fake tagger that records what it saw."""
    from app.main import app

    seen = []

    def fake_tagger(image: bytes, *, media_type: str) -> TagSuggestion:
        seen.append((image, media_type))
        return TagSuggestion(name="Белая рубашка", category="top", color="white", seasons=["summer"])

    app.dependency_overrides[get_photo_store] = lambda: store
    app.dependency_overrides[get_tagger] = lambda: fake_tagger
    limiter = RateLimiter(limit=2, window_seconds=3600)
    app.dependency_overrides[get_tag_limiter] = lambda: limiter
    client.seen = seen
    return client


@pytest.fixture
def as_user(db):
    from app.main import app
    from app.middleware.auth import get_current_user

    db.add(User(id=3, telegram_id=333, first_name="Чужой", is_active=True, household_id=2))
    db.commit()

    def _switch(user_id: int):
        app.dependency_overrides[get_current_user] = lambda: db.get(User, user_id)

    return _switch


def _upload(client, data: bytes = JPEG, name: str = "shirt.jpg"):
    return client.post("/wardrobe/items", files={"photo": (name, data, "image/jpeg")})


def test_upload_creates_item_and_stores_photo(tagged, photo_dir):
    resp = _upload(tagged)
    assert resp.status_code == 201
    item = resp.json()
    assert item["category"] == "other" and item["seasons"] == [] and item["name"] is None
    photo = tagged.get(f"/wardrobe/items/{item['id']}/photo")
    assert photo.status_code == 200
    assert photo.headers["content-type"] == "image/jpeg"
    assert photo.content == JPEG
    assert len(_stored(photo_dir)) == 1


def test_upload_rejects_non_image_bytes_even_with_image_content_type(tagged, photo_dir):
    resp = tagged.post("/wardrobe/items", files={"photo": ("x.jpg", b"<html>", "image/jpeg")})
    assert resp.status_code == 422
    assert tagged.get("/wardrobe/items").json() == []
    assert _stored(photo_dir) == []


def test_upload_rejects_photo_over_5_mb(tagged):
    resp = _upload(tagged, JPEG + b"\x00" * (5 * 1024 * 1024))
    assert resp.status_code == 422
    assert "5 МБ" in resp.json()["detail"]


def test_patch_applies_only_sent_fields_and_null_clears(tagged):
    item_id = _upload(tagged).json()["id"]
    resp = tagged.patch(f"/wardrobe/items/{item_id}", json={
        "name": "  Льняная рубашка ", "category": "top", "color": "white",
        "seasons": ["summer", "spring", "summer"], "brand": "Zara"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["name"] == "Льняная рубашка"
    assert body["seasons"] == ["summer", "spring"]
    resp = tagged.patch(f"/wardrobe/items/{item_id}", json={"brand": None})
    assert resp.json()["brand"] is None and resp.json()["color"] == "white"


@pytest.mark.parametrize("body", [{"category": "spaceship"}, {"category": None}, {"color": "teal"},
                                  {"name": "x" * 101}, {"seasons": ["monsoon"]}])
def test_patch_rejects_invalid_values(tagged, body):
    item_id = _upload(tagged).json()["id"]
    assert tagged.patch(f"/wardrobe/items/{item_id}", json=body).status_code == 422


def test_suggest_tags_returns_guess_without_saving_it(tagged):
    item_id = _upload(tagged, PNG, "x.png").json()["id"]
    resp = tagged.post(f"/wardrobe/items/{item_id}/suggest-tags")
    assert resp.status_code == 200
    assert resp.json() == {"name": "Белая рубашка", "category": "top", "color": "white", "seasons": ["summer"]}
    assert tagged.seen == [(PNG, "image/png")]
    assert tagged.get("/wardrobe/items").json()[0]["category"] == "other"


def test_suggest_tags_is_rate_limited_per_user(tagged):
    item_id = _upload(tagged).json()["id"]
    codes = [tagged.post(f"/wardrobe/items/{item_id}/suggest-tags").status_code for _ in range(3)]
    assert codes == [200, 200, 429]


def test_delete_item_removes_photo_and_outfit_links(tagged, photo_dir):
    a, b = (_upload(tagged).json()["id"] for _ in range(2))
    outfit = tagged.post("/wardrobe/outfits", json={"name": "Офис", "item_ids": [a, b]}).json()
    assert tagged.delete(f"/wardrobe/items/{a}").status_code == 204
    assert len(_stored(photo_dir)) == 1
    outfits = tagged.get("/wardrobe/outfits").json()
    assert [i["id"] for i in outfits[0]["items"]] == [b] and outfits[0]["id"] == outfit["id"]


def test_outfit_keeps_item_order_and_can_be_updated(tagged):
    a, b, c = (_upload(tagged).json()["id"] for _ in range(3))
    resp = tagged.post("/wardrobe/outfits", json={"name": "Прогулка", "item_ids": [c, a]})
    assert resp.status_code == 201
    outfit = resp.json()
    assert [i["id"] for i in outfit["items"]] == [c, a]
    resp = tagged.patch(f"/wardrobe/outfits/{outfit['id']}", json={"item_ids": [a, b, c], "name": "Выходные"})
    assert resp.status_code == 200
    assert resp.json()["name"] == "Выходные"
    assert [i["id"] for i in resp.json()["items"]] == [a, b, c]
    assert tagged.delete(f"/wardrobe/outfits/{outfit['id']}").status_code == 204
    assert tagged.get("/wardrobe/outfits").json() == []


@pytest.mark.parametrize("item_ids", [[], [1, 1]])
def test_outfit_rejects_empty_or_duplicate_items(tagged, item_ids):
    assert tagged.post("/wardrobe/outfits", json={"name": "X", "item_ids": item_ids}).status_code == 422


def test_items_are_personal_within_household(tagged, as_user):
    item_id = _upload(tagged).json()["id"]
    as_user(2)
    assert tagged.get("/wardrobe/items").json() == []
    assert tagged.get(f"/wardrobe/items/{item_id}/photo").status_code == 404


def test_other_household_gets_404_everywhere(tagged, as_user):
    item_id = _upload(tagged).json()["id"]
    outfit_id = tagged.post("/wardrobe/outfits", json={"name": "Мой", "item_ids": [item_id]}).json()["id"]
    as_user(3)
    assert tagged.get(f"/wardrobe/items/{item_id}/photo").status_code == 404
    assert tagged.patch(f"/wardrobe/items/{item_id}", json={"name": "x"}).status_code == 404
    assert tagged.post(f"/wardrobe/items/{item_id}/suggest-tags").status_code == 404
    assert tagged.delete(f"/wardrobe/items/{item_id}").status_code == 404
    assert tagged.patch(f"/wardrobe/outfits/{outfit_id}", json={"name": "x"}).status_code == 404
    assert tagged.delete(f"/wardrobe/outfits/{outfit_id}").status_code == 404
    assert tagged.post("/wardrobe/outfits", json={"name": "Чужое", "item_ids": [item_id]}).status_code == 404
    assert tagged.get("/wardrobe/outfits").json() == []


@pytest.mark.parametrize("method,path", [
    ("get", "/wardrobe/items"), ("post", "/wardrobe/items"), ("get", "/wardrobe/items/1/photo"),
    ("post", "/wardrobe/items/1/suggest-tags"), ("post", "/wardrobe/items/1/rotate"),
    ("post", "/wardrobe/items/1/cutout"),
    ("get", "/wardrobe/outfits"), ("post", "/wardrobe/outfits"),
])
def test_wardrobe_requires_valid_token(db, method, path):
    from app.main import app

    app.dependency_overrides.clear()
    resp = getattr(TestClient(app), method)(path, headers={"Authorization": "Bearer not-a-token"})
    assert resp.status_code == 401


def _image(width: int = 40, height: int = 20) -> bytes:
    """A real PNG: left half red, right half blue, so rotation is observable."""
    img = Image.new("RGB", (width, height), "blue")
    img.paste("red", (0, 0, width // 2, height))
    out = BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()


def _size(data: bytes) -> tuple[int, int]:
    return Image.open(BytesIO(data)).size


def test_new_items_join_the_cutout_queue(tagged):
    assert _upload(tagged).json()["cutout"] == "pending"


def test_new_items_skip_the_queue_when_cutout_is_disabled(tagged):
    from app.main import app

    app.dependency_overrides[get_cutout_enabled] = lambda: False
    item_id = _upload(tagged).json()["id"]
    assert tagged.get("/wardrobe/items").json()[0]["cutout"] == "off"
    assert tagged.post(f"/wardrobe/items/{item_id}/cutout", json={"enabled": True}).status_code == 422


def test_rotating_turns_the_photo_clockwise_under_a_new_version(tagged, photo_dir):
    item = _upload(tagged, _image(), "x.png").json()
    resp = tagged.post(f"/wardrobe/items/{item['id']}/rotate")
    assert resp.status_code == 200
    assert resp.json()["photo_version"] != item["photo_version"]
    photo = Image.open(BytesIO(tagged.get(f"/wardrobe/items/{item['id']}/photo").content)).convert("RGB")
    assert photo.size == (20, 40)
    assert photo.getpixel((10, 5)) == (255, 0, 0)  # the left half is now on top
    assert len(_stored(photo_dir)) == 1


def test_rotating_a_cut_out_item_turns_both_files(tagged, db, store, photo_dir):
    from app.wardrobe.models import WardrobeItem

    item_id = _upload(tagged, _image(), "x.png").json()["id"]
    item = db.get(WardrobeItem, item_id)
    item.photo_filename, item.cutout_state = store.save(_image(30, 10)), "done"
    db.commit()
    tagged.post(f"/wardrobe/items/{item_id}/rotate")
    db.refresh(item)
    assert _size(store.read(item.photo_filename)) == (10, 30)
    assert _size(store.read(item.original_filename)) == (20, 40)
    assert len(_stored(photo_dir)) == 2


def test_turning_cutout_off_shows_the_original_and_deletes_the_cutout(tagged, db, store, photo_dir):
    from app.wardrobe.models import WardrobeItem

    item_id = _upload(tagged).json()["id"]
    item = db.get(WardrobeItem, item_id)
    item.photo_filename, item.cutout_state = store.save(PNG), "done"
    db.commit()
    resp = tagged.post(f"/wardrobe/items/{item_id}/cutout", json={"enabled": False})
    assert resp.json()["cutout"] == "off"
    assert tagged.get(f"/wardrobe/items/{item_id}/photo").content == JPEG
    assert len(_stored(photo_dir)) == 1
    assert tagged.post(f"/wardrobe/items/{item_id}/cutout", json={"enabled": True}).json()["cutout"] == "pending"


def test_deleting_an_item_removes_original_and_cutout(tagged, db, store, photo_dir):
    from app.wardrobe.models import WardrobeItem

    item_id = _upload(tagged).json()["id"]
    item = db.get(WardrobeItem, item_id)
    item.photo_filename = store.save(PNG)
    db.commit()
    assert tagged.delete(f"/wardrobe/items/{item_id}").status_code == 204
    assert _stored(photo_dir) == []


def test_other_household_cannot_rotate_or_toggle_cutout(tagged, as_user, photo_dir):
    item_id = _upload(tagged, _image(), "x.png").json()["id"]
    as_user(3)
    assert tagged.post(f"/wardrobe/items/{item_id}/rotate").status_code == 404
    assert tagged.post(f"/wardrobe/items/{item_id}/cutout", json={"enabled": False}).status_code == 404
    assert len(_stored(photo_dir)) == 1
