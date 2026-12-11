"""File storage. Local disk today; swap this module for S3/MinIO later without touching the routes.
Every stored path is *relative* to STORAGE_DIR and is served publicly at /media/<path>."""
import uuid
from io import BytesIO
from pathlib import Path

import numpy as np
from fastapi import HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError

from .config import get_settings

ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}


def media_url(path: str | None) -> str | None:
    return f"/media/{path}" if path else None


def abs_path(rel: str) -> Path:
    return get_settings().storage_dir / rel


def _new_name(subdir: str, ext: str) -> str:
    return f"{subdir}/{uuid.uuid4().hex}.{ext}"


def read_upload_as_image(file: UploadFile) -> Image.Image:
    """Validate type + size and decode. Re-encoding later strips EXIF/metadata and any embedded payloads."""
    s = get_settings()
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(415, "Unsupported file type. Upload a JPG, PNG or WebP image.")
    limit = s.max_upload_mb * 1024 * 1024
    data = file.file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, f"Image is larger than {s.max_upload_mb} MB.")
    try:
        img = Image.open(BytesIO(data))
        img.load()
    except (UnidentifiedImageError, OSError):
        raise HTTPException(422, "This file could not be read as an image.")
    if min(img.size) < 32:
        raise HTTPException(422, "Image is too small (minimum 32 px on each side).")
    return img.convert("RGB")


def save_pil(img: Image.Image, subdir: str, fmt: str = "JPEG") -> str:
    ext = "jpg" if fmt == "JPEG" else fmt.lower()
    rel = _new_name(subdir, ext)
    p = abs_path(rel)
    p.parent.mkdir(parents=True, exist_ok=True)
    kwargs = {"quality": 92} if fmt == "JPEG" else {}
    img.save(p, format=fmt, **kwargs)
    return rel


def save_array(arr: np.ndarray, subdir: str, fmt: str = "JPEG") -> str:
    return save_pil(Image.fromarray(arr), subdir, fmt)


def load_array(rel: str) -> np.ndarray:
    return np.array(Image.open(abs_path(rel)).convert("RGB"))
