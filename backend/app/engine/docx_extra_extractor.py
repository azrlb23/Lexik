from __future__ import annotations

import logging
import xml.etree.ElementTree as ET
import zipfile
from typing import Any

logger = logging.getLogger(__name__)

_W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
_MC_NS = "http://schemas.openxmlformats.org/markup-compatibility/2006"
_TEXT_TAGS = frozenset({f"{{{_W_NS}}}t", f"{{{_M_NS}}}t"})
_ALT_TAG = f"{{{_MC_NS}}}AlternateContent"
_CHOICE_TAG = f"{{{_MC_NS}}}Choice"
_FALLBACK_TAG = f"{{{_MC_NS}}}Fallback"
_W_ID = f"{{{_W_NS}}}id"
_W_TYPE = f"{{{_W_NS}}}type"


def _walk_elem(elem: Any, chunks: list[str], root: Any) -> None:
    tag_str = elem.tag if isinstance(elem.tag, str) else ""
    local = tag_str.rsplit("}", 1)[-1]
    if elem is not root and local in ("p", "txbxContent", "oMathPara"):
        if chunks and not chunks[-1].endswith((" ", "\n", "\t")):
            chunks.append(" ")
    if tag_str in _TEXT_TAGS:
        if elem.text:
            chunks.append(elem.text)
    elif tag_str == f"{{{_W_NS}}}tab":
        chunks.append("\t")
    elif tag_str in (f"{{{_W_NS}}}br", f"{{{_W_NS}}}cr"):
        chunks.append("\n")

    if tag_str == _ALT_TAG:
        has_choice = any(getattr(c, "tag", None) == _CHOICE_TAG for c in elem)
        for child in elem:
            if has_choice and getattr(child, "tag", None) == _FALLBACK_TAG:
                continue
            _walk_elem(child, chunks, root)
        return

    for child in elem:
        _walk_elem(child, chunks, root)


def extract_paragraph_full_text(p_elem: Any) -> str:
    """Mengekstrak teks w:t, persamaan m:t (oMath), dan kotak teks w:txbxContent sesuai urutan XML."""
    node = getattr(p_elem, "_p", p_elem)
    if node is None:
        return ""
    chunks: list[str] = []
    _walk_elem(node, chunks, node)
    return "".join(chunks).strip()


def _parse_notes_xml(raw_xml: bytes, note_tag: str) -> list[str]:
    root = ET.fromstring(raw_xml)
    notes: list[str] = []
    for elem in root.findall(f".//{{{_W_NS}}}{note_tag}"):
        note_type = (elem.get(_W_TYPE) or elem.get("type") or "").lower()
        if note_type in ("separator", "continuationseparator"):
            continue
        raw_id = elem.get(_W_ID) or elem.get("id")
        try:
            if raw_id is not None and int(raw_id) <= 0:
                continue
        except ValueError:
            pass
        p_elems = elem.findall(f"./{{{_W_NS}}}p")
        if p_elems:
            text = " ".join(t for p in p_elems if (t := extract_paragraph_full_text(p)))
        else:
            text = extract_paragraph_full_text(elem)
        cleaned = " ".join(text.split())
        if cleaned:
            notes.append(cleaned)
    return notes


def extract_docx_notes(file_path: str) -> list[str]:
    """Membaca word/footnotes.xml dan word/endnotes.xml dari berkas .docx."""
    notes: list[str] = []
    try:
        with zipfile.ZipFile(file_path, "r") as zf:
            names = set(zf.namelist())
            for xml_name, tag in (("word/footnotes.xml", "footnote"), ("word/endnotes.xml", "endnote")):
                if xml_name in names:
                    notes.extend(_parse_notes_xml(zf.read(xml_name), tag))
    except (OSError, zipfile.BadZipFile, ET.ParseError) as exc:
        logger.debug("Gagal ekstrak catatan kaki DOCX %s: %s", file_path, exc)
    return notes
