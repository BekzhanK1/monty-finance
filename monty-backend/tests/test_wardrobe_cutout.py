from io import BytesIO

import pytest
from PIL import Image

from app.core.config import SessionLocal
from app.wardrobe.models import WardrobeItem
from app.wardrobe.services.cutout import CutoutError, compose_square, drop_specks
from app.wardrobe.services.cutout_jobs import drain, process_next
from app.wardrobe.services.photos import PhotoStore


def _png(img: Image.Image) -> bytes:
    out = BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()


ORIGINAL = _png(Image.new("RGB", (40, 20), "white"))
CUTOUT = _png(Image.new("RGBA", (10, 10), (255, 0, 0, 255)))


@pytest.fixture
def store(tmp_path):
    return PhotoStore(tmp_path)


@pytest.fixture
def pending(db, store):
    """A pending item whose original is on disk."""
    name = store.save(ORIGINAL)
    item = WardrobeItem(household_id=1, owner_user_id=1, photo_filename=name, original_filename=name,
                        category="top", seasons=[], cutout_state="pending")
    db.add(item)
    db.commit()
    return item


def test_compose_square_trims_and_centres_the_item():
    img = Image.new("RGBA", (100, 60), (0, 0, 0, 0))
    img.paste((0, 0, 255, 255), (10, 20, 50, 40))  # a 40×20 item off-centre
    out = compose_square(img)
    assert out.size == (48, 48)  # 40 + 2 × 10 % padding
    assert out.getpixel((24, 24))[3] == 255
    assert out.getpixel((1, 1))[3] == 0


def test_drop_specks_keeps_the_object_and_clears_crumbs():
    mask = Image.new("L", (256, 256), 0)
    mask.paste(255, (60, 40, 200, 200))  # the item
    mask.paste(255, (10, 230, 18, 238))  # a crumb on the floor
    cleaned = drop_specks(mask)
    assert cleaned.getpixel((130, 120)) == 255
    assert cleaned.getpixel((14, 234)) == 0


def test_drop_specks_keeps_two_large_parts_like_a_pair_of_shoes():
    mask = Image.new("L", (256, 256), 0)
    mask.paste(255, (20, 80, 110, 180))
    mask.paste(255, (140, 90, 230, 190))
    cleaned = drop_specks(mask)
    assert cleaned.getpixel((60, 130)) == 255 and cleaned.getpixel((180, 140)) == 255


def test_compose_square_rejects_an_empty_mask():
    with pytest.raises(CutoutError):
        compose_square(Image.new("RGBA", (10, 10), (0, 0, 0, 0)))


def test_job_replaces_the_shown_photo_and_keeps_the_original(db, store, pending):
    seen = []
    cutter = lambda image: seen.append(image) or CUTOUT  # noqa: E731
    assert process_next(SessionLocal, store=store, cutter=cutter) is True
    db.refresh(pending)
    assert pending.cutout_state == "done"
    assert store.read(pending.photo_filename) == CUTOUT
    assert store.read(pending.original_filename) == ORIGINAL
    assert seen == [ORIGINAL]
    assert process_next(SessionLocal, store=store, cutter=cutter) is False


def test_job_marks_failures_and_keeps_the_original(db, store, pending, caplog):
    def broken(_image: bytes) -> bytes:
        raise RuntimeError("model crashed")

    process_next(SessionLocal, store=store, cutter=broken)
    db.refresh(pending)
    assert pending.cutout_state == "failed"
    assert pending.photo_filename == pending.original_filename
    assert "wardrobe cutout failed" in caplog.text


def test_job_discards_a_result_when_the_photo_changed_meanwhile(db, store, pending, tmp_path):
    rotated = store.save(ORIGINAL)

    def cutter_while_user_rotates(_image: bytes) -> bytes:
        with SessionLocal() as other:
            item = other.get(WardrobeItem, pending.id)
            item.original_filename = item.photo_filename = rotated
            other.commit()
        return CUTOUT

    process_next(SessionLocal, store=store, cutter=cutter_while_user_rotates)
    db.refresh(pending)
    assert pending.cutout_state == "pending"  # picked up again with the rotated photo
    assert pending.photo_filename == rotated
    assert CUTOUT not in [p.read_bytes() for p in tmp_path.iterdir()]


def test_drain_processes_a_bounded_batch(db, store):
    for _ in range(3):
        name = store.save(ORIGINAL)
        db.add(WardrobeItem(household_id=1, owner_user_id=1, photo_filename=name, original_filename=name,
                            category="top", seasons=[], cutout_state="pending"))
    db.commit()
    assert drain(SessionLocal, store=store, cutter=lambda _: CUTOUT, limit=2) == 2
    assert drain(SessionLocal, store=store, cutter=lambda _: CUTOUT, limit=2) == 1
