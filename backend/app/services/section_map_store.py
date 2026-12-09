"""Penyimpanan sidecar peta bagian dokumen (.sections.json)."""
from __future__ import annotations

import contextlib
import hashlib
import json
import logging
import os
from typing import Any

from app.engine.file_text_extractor import extract_structured_text
from app.engine.section_detector import SectionMap, SectionSpan, detect_sections
from app.engine.section_types import SectionType
from app.services.text_cache import section_path_for

logger = logging.getLogger(__name__)
SCHEMA_VERSION = 1


def _text_sha256(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()


def _encode_span(span: SectionSpan) -> dict[str, Any]:
    return {
        "start": span.start,
        "end": span.end,
        "type": span.type.value,
        "confidence": span.confidence,
    }


def _decode_span(raw: Any) -> SectionSpan:
    if not isinstance(raw, dict):
        raise ValueError("Invalid span payload")
    start = raw["start"]
    end = raw["end"]
    conf = raw["confidence"]
    if (
        isinstance(start, bool)
        or isinstance(end, bool)
        or isinstance(conf, bool)
        or not isinstance(start, int)
        or not isinstance(end, int)
        or not isinstance(conf, (int, float))
        or start < 0
        or end < start
    ):
        raise ValueError("Invalid span fields")
    stype = SectionType(raw["type"])
    return SectionSpan(start=start, end=end, type=stype, confidence=float(conf))


def write_section_map(doc_id: Any, smap: SectionMap, text: str) -> None:
    """Tulis peta bagian ke berkas sidecar dengan izin 0o600."""
    if not doc_id:
        return
    path = section_path_for(doc_id)
    payload = {
        "version": SCHEMA_VERSION,
        "sha256": _text_sha256(text),
        "sections": [_encode_span(s) for s in smap.sections],
        "blocks": [_encode_span(s) for s in smap.blocks],
    }
    with contextlib.suppress(OSError):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload), encoding="utf-8")
        os.chmod(path, 0o600)


def read_section_map(doc_id: Any, text: str) -> SectionMap | None:
    """Baca dan validasi sidecar peta bagian terhadap versi skema dan hash teks."""
    if not doc_id:
        return None
    path = section_path_for(doc_id)
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return None
        ver = data.get("version")
        if isinstance(ver, bool) or ver != SCHEMA_VERSION:
            return None
        if data.get("sha256") != _text_sha256(text):
            return None
        raw_sections = data.get("sections")
        raw_blocks = data.get("blocks")
        if not isinstance(raw_sections, list) or not isinstance(raw_blocks, list):
            return None
        sections = [_decode_span(item) for item in raw_sections]
        blocks = [_decode_span(item) for item in raw_blocks]
        return SectionMap(sections=sections, blocks=blocks)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError, ValueError):
        return None


def get_or_build_section_map(
    doc_id: Any, file_path: str, mime_type: str | None = None
) -> SectionMap:
    """Muat peta bagian dari sidecar atau bangun ulang dari naskah; tidak pernah melempar galat."""
    try:
        structured = extract_structured_text(file_path, mime_type)
        cached = read_section_map(doc_id, structured.text)
        if cached is not None:
            return cached
        smap = detect_sections(structured)
        if structured.text and structured.text.strip():
            write_section_map(doc_id, smap, structured.text)
        return smap
    except Exception as err:  # noqa: BLE001
        logger.warning("Failed to build section map for %s: %s", doc_id, err)
        return SectionMap([], [])
