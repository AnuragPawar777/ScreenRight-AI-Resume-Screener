"""File-handling helpers: validation, safe storage and hashing of uploads."""

import hashlib
import uuid
from dataclasses import dataclass
from pathlib import Path

from fastapi import UploadFile

from app.config import get_settings
from app.services.parser import SUPPORTED_EXTENSIONS

_CHUNK = 1024 * 1024

# Leading bytes expected for each binary format.
_MAGIC = {".pdf": b"%PDF", ".docx": b"PK\x03\x04"}


class UploadValidationError(Exception):
    pass


@dataclass
class StoredFile:
    original_name: str
    path: Path
    sha256: str


def safe_display_name(filename: str | None) -> str:
    """Strip any client-supplied directory components."""
    name = Path((filename or "resume").replace("\\", "/")).name
    return name[:255] or "resume"


async def save_upload(file: UploadFile, dest_dir: Path | None = None) -> StoredFile:
    """Validate and persist an upload under a random name.

    The client filename is never used as a path, which prevents path traversal
    and collisions between uploads with the same name.
    """
    settings = get_settings()
    dest_dir = dest_dir or settings.upload_dir
    dest_dir.mkdir(parents=True, exist_ok=True)

    display = safe_display_name(file.filename)
    ext = Path(display).suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise UploadValidationError(
            f"Unsupported file type '{ext or 'none'}'. Allowed: "
            + ", ".join(sorted(SUPPORTED_EXTENSIONS))
        )

    max_bytes = settings.max_upload_mb * 1024 * 1024
    target = dest_dir / f"{uuid.uuid4().hex}{ext}"
    digest = hashlib.sha256()
    size = 0
    first = b""
    try:
        with target.open("wb") as out:
            while chunk := await file.read(_CHUNK):
                if not first:
                    first = chunk[:8]
                size += len(chunk)
                if size > max_bytes:
                    raise UploadValidationError(
                        f"File exceeds the {settings.max_upload_mb} MB limit"
                    )
                digest.update(chunk)
                out.write(chunk)
        if size == 0:
            raise UploadValidationError("File is empty")
        magic = _MAGIC.get(ext)
        if magic and not first.startswith(magic):
            raise UploadValidationError(f"File content does not look like a {ext} file")
    except BaseException:
        target.unlink(missing_ok=True)
        raise

    return StoredFile(original_name=display, path=target, sha256=digest.hexdigest())


def delete_file(path: str | Path | None) -> None:
    if path:
        Path(path).unlink(missing_ok=True)
