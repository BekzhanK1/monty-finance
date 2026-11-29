"""Photo storage on local disk.

The image type is detected from the file's first bytes, not from the client's Content-Type,
so only real JPEG/PNG/WebP files are stored and served back.
"""

import re
from pathlib import Path
from uuid import uuid4

from app.core.errors import InvalidInputError

MEDIA_TYPES = {"jpg": "image/jpeg", "png": "image/png", "webp": "image/webp"}
_FILENAME = re.compile(r"^[0-9a-f]{32}\.(jpg|png|webp)$")


def detect_image_type(data: bytes) -> str | None:
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def media_type(filename: str) -> str:
    return MEDIA_TYPES[filename.rsplit(".", 1)[-1]]


class PhotoStore:
    def __init__(self, root: Path):
        self._root = root

    def save(self, data: bytes) -> str:
        kind = detect_image_type(data)
        if kind is None:
            raise InvalidInputError("Нужна фотография в формате JPEG, PNG или WebP.")
        filename = f"{uuid4().hex}.{kind}"
        self._root.mkdir(parents=True, exist_ok=True)
        (self._root / filename).write_bytes(data)
        return filename

    def path(self, filename: str) -> Path:
        # Names come from our DB, but never let a malformed one escape the media root.
        if not _FILENAME.match(filename):
            raise ValueError(f"unexpected photo filename length={len(filename)}")
        return self._root / filename

    def read(self, filename: str) -> bytes:
        return self.path(filename).read_bytes()

    def delete(self, filename: str) -> None:
        self.path(filename).unlink(missing_ok=True)
