from __future__ import annotations

from pathlib import Path
import re
from typing import Any

import docx
from lxml import etree

from app.services.ooxml_run_stitcher import W_NS

_TOC_RE = re.compile(r"\b(?:TOC|PAGEREF)\b", re.IGNORECASE)
_FLD_SIMPLE_TAG = f"{{{W_NS}}}fldSimple"
_INSTR_TEXT_TAG = f"{{{W_NS}}}instrText"
_INSTR_ATTR = f"{{{W_NS}}}instr"
_UPDATE_FIELDS_TAG = f"{{{W_NS}}}updateFields"
_VAL_ATTR = f"{{{W_NS}}}val"


def has_genuine_toc_fields(doc_obj: Any) -> bool:
    """Memeriksa apakah dokumen memiliki field TOC atau PAGEREF asli di XML."""
    root = getattr(doc_obj, "element", doc_obj)
    if root is None:
        return False
    for fld in root.findall(f".//{_FLD_SIMPLE_TAG}"):
        instr = fld.get(_INSTR_ATTR) or fld.get("instr") or ""
        if _TOC_RE.search(instr):
            return True
    for instr_el in root.findall(f".//{_INSTR_TEXT_TAG}"):
        if instr_el.text and _TOC_RE.search(instr_el.text):
            return True
    return False


def mark_update_fields_if_safe(docx_path: Path) -> bool:
    """Menandai updateFields=true hanya jika TOC berbasis field asli terdeteksi."""
    doc = docx.Document(str(docx_path))
    if not has_genuine_toc_fields(doc):
        return False
    settings_el = doc.settings.element
    existing = settings_el.find(_UPDATE_FIELDS_TAG)
    if existing is None:
        existing = etree.SubElement(settings_el, _UPDATE_FIELDS_TAG)
    existing.set(_VAL_ATTR, "true")
    doc.save(str(docx_path))
    return True
