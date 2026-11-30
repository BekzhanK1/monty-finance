"""Background removal for item photos.

A small U²-Net model ("silueta", 44 MB, the same weights rembg ships) runs on onnxruntime on the
CPU. The model is downloaded once into the media dir. onnxruntime and numpy are imported lazily,
so the API and the tests start without them being loaded.
"""

import hashlib
import logging
from io import BytesIO
from pathlib import Path
from threading import Lock
from typing import Protocol

import httpx
from PIL import Image, ImageOps

from app.core.errors import InvalidInputError

logger = logging.getLogger(__name__)

MODEL_URL = "https://github.com/danielgatis/rembg/releases/download/v0.0.0/silueta.onnx"
MODEL_SHA256 = "75da6c8d2f8096ec743d071951be73b4a8bc7b3e51d9a6625d63644f90ffeedb"
MODEL_FILE = "silueta.onnx"
DOWNLOAD_TIMEOUT_SECONDS = 30
INPUT_SIZE = 320
MEAN = (0.485, 0.456, 0.406)
STD = (0.229, 0.224, 0.225)

OUTPUT_MAX_SIDE = 1024
# Empty margin around the item on the square canvas, as a share of the item's longer side.
PADDING = 0.1
# Alpha below this counts as background when trimming.
ALPHA_FLOOR = 24
# Mask resolution for finding separate blobs, and the smallest blob kept, relative to the largest.
ISLAND_GRID = 128
ISLAND_MIN_SHARE = 0.15


class CutoutError(InvalidInputError):
    def __init__(self, message: str = "Не удалось найти вещь на фото"):
        super().__init__(message)


class Cutter(Protocol):
    def __call__(self, image: bytes) -> bytes: ...


def open_upright(image: bytes) -> Image.Image:
    """Decode and apply the camera's EXIF rotation, so pixels match what people see."""
    return ImageOps.exif_transpose(Image.open(BytesIO(image)))


def to_png(img: Image.Image) -> bytes:
    out = BytesIO()
    img.save(out, format="PNG", optimize=True)
    return out.getvalue()


def _blobs(solid: list[list[bool]]) -> list[list[tuple[int, int]]]:
    """4-connected groups of True cells, found with an iterative flood fill."""
    h, w = len(solid), len(solid[0])
    seen = [[False] * w for _ in range(h)]
    blobs = []
    for y in range(h):
        for x in range(w):
            if not solid[y][x] or seen[y][x]:
                continue
            seen[y][x] = True
            stack, blob = [(y, x)], []
            while stack:
                cy, cx = stack.pop()
                blob.append((cy, cx))
                for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                    if 0 <= ny < h and 0 <= nx < w and solid[ny][nx] and not seen[ny][nx]:
                        seen[ny][nx] = True
                        stack.append((ny, nx))
            blobs.append(blob)
    return blobs


def drop_specks(mask: Image.Image) -> Image.Image:
    """Keep the main object: clear blobs much smaller than the largest (crumbs, floor bits)."""
    small = mask.resize((ISLAND_GRID, ISLAND_GRID), Image.BILINEAR)
    px = small.load()
    solid = [[px[x, y] >= ALPHA_FLOOR for x in range(ISLAND_GRID)] for y in range(ISLAND_GRID)]
    blobs = _blobs(solid)
    if len(blobs) < 2:
        return mask
    largest = max(len(b) for b in blobs)
    keep = Image.new("L", (ISLAND_GRID, ISLAND_GRID), 0)
    kp = keep.load()
    for blob in blobs:
        if len(blob) >= largest * ISLAND_MIN_SHARE:
            for y, x in blob:
                kp[x, y] = 255
    # Grow the kept area a little so edges of the object are never clipped by the coarse grid.
    keep = keep.resize(mask.size, Image.BILINEAR).point(lambda v: 255 if v else 0)
    return Image.composite(mask, Image.new("L", mask.size, 0), keep)


def compose_square(rgba: Image.Image) -> Image.Image:
    """Trim transparent edges, centre the item on a square transparent canvas, cap its size."""
    alpha = rgba.getchannel("A").point(lambda a: 255 if a >= ALPHA_FLOOR else 0)
    box = alpha.getbbox()
    if box is None:
        raise CutoutError()
    item = rgba.crop(box)
    side = round(max(item.size) * (1 + 2 * PADDING))
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    canvas.paste(item, ((side - item.width) // 2, (side - item.height) // 2))
    if side > OUTPUT_MAX_SIDE:
        canvas = canvas.resize((OUTPUT_MAX_SIDE, OUTPUT_MAX_SIDE), Image.LANCZOS)
    return canvas


def rotate_clockwise(image: bytes) -> bytes:
    """The same photo turned a quarter clockwise. PNG stays PNG (lossless, keeps transparency);
    anything else becomes JPEG."""
    lossless = Image.open(BytesIO(image)).format == "PNG"
    rotated = open_upright(image).transpose(Image.ROTATE_270)
    if lossless:
        return to_png(rotated)
    out = BytesIO()
    rotated.convert("RGB").save(out, format="JPEG", quality=90)
    return out.getvalue()


class OnnxCutter:
    """Thread-safe and loads the model on first use."""

    def __init__(self, model_dir: Path):
        self._path = model_dir / MODEL_FILE
        self._session = None
        self._lock = Lock()

    def __call__(self, image: bytes) -> bytes:
        img = open_upright(image).convert("RGB")
        rgba = img.convert("RGBA")
        rgba.putalpha(drop_specks(self._mask(img)))
        return to_png(compose_square(rgba))

    def _mask(self, img: Image.Image) -> Image.Image:
        import numpy as np

        small = np.asarray(img.resize((INPUT_SIZE, INPUT_SIZE), Image.LANCZOS), dtype=np.float32)
        small /= max(float(small.max()), 1e-6)
        x = ((small - np.array(MEAN, dtype=np.float32)) / np.array(STD, dtype=np.float32)).transpose(2, 0, 1)[None]
        session = self._load()
        pred = session.run(None, {session.get_inputs()[0].name: x.astype(np.float32)})[0][0, 0]
        pred = (pred - pred.min()) / max(float(pred.max() - pred.min()), 1e-6)
        return Image.fromarray((pred * 255).astype(np.uint8), mode="L").resize(img.size, Image.LANCZOS)

    def _load(self):
        with self._lock:
            if self._session is None:
                import onnxruntime

                if not self._path.exists():
                    self._download()
                options = onnxruntime.SessionOptions()
                options.intra_op_num_threads = 1  # leave the second core to the API
                self._session = onnxruntime.InferenceSession(
                    str(self._path), sess_options=options, providers=["CPUExecutionProvider"])
            return self._session

    def _download(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._path.with_suffix(".part")
        digest = hashlib.sha256()
        with httpx.stream("GET", MODEL_URL, follow_redirects=True, timeout=DOWNLOAD_TIMEOUT_SECONDS) as r:
            r.raise_for_status()
            with tmp.open("wb") as f:
                for chunk in r.iter_bytes():
                    digest.update(chunk)
                    f.write(chunk)
        if digest.hexdigest() != MODEL_SHA256:
            tmp.unlink(missing_ok=True)
            raise RuntimeError("cutout model checksum mismatch")
        tmp.rename(self._path)
        logger.info("cutout model downloaded bytes=%d", self._path.stat().st_size)
