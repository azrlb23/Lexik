from __future__ import annotations

import contextlib
import os
from pathlib import Path
from typing import Any

from app.core.config import settings
from app.services.safe_extract import extract_text_limited


def cache_path_for(doc_id: Any) -> Path:
    return Path(settings.UPLOAD_DIR) / f"{doc_id}.txt"


def section_path_for(doc_id: Any) -> Path:
    return Path(settings.UPLOAD_DIR) / f"{doc_id}.sections.json"


def read_cached_text(doc_id: Any) -> str | None:
    if not doc_id:
        return None
    path = cache_path_for(doc_id)
    if not path.is_file():
        return None
    with contextlib.suppress(OSError, UnicodeDecodeError):
        txt = path.read_text(encoding="utf-8")
        return txt if txt.strip() else None
    return None


def write_cached_text(doc_id: Any, text: str) -> None:
    if not doc_id or not text or not text.strip():
        return
    path = cache_path_for(doc_id)
    with contextlib.suppress(OSError):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        os.chmod(path, 0o600)


def delete_cached_text(doc_id: Any) -> None:
    if not doc_id:
        return
    with contextlib.suppress(OSError):
        cache_path_for(doc_id).unlink(missing_ok=True)
    with contextlib.suppress(OSError):
        section_path_for(doc_id).unlink(missing_ok=True)


def get_or_extract_document_text(
    doc_id: Any, stored_filename: str | None, mime_type: str | None
) -> str | None:
    cached = read_cached_text(doc_id)
    if cached is not None:
        return cached
    if not stored_filename:
        return None
    file_path = Path(settings.UPLOAD_DIR) / stored_filename
    if not file_path.is_file():
        return None
    try:
        extracted = extract_text_limited(str(file_path), mime_type)
    except Exception:
        return None
    if extracted and extracted.strip():
        write_cached_text(doc_id, extracted)
        return extracted
    return None
