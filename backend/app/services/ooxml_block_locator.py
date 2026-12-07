from __future__ import annotations

import copy
import tempfile
from pathlib import Path
from typing import Any

import docx

from app.services.ooxml_block_indexer import _build_table_block, _find_skip_fallback, _para_plain_text, index_docx_blocks, iter_body_blocks
from app.services.ooxml_page_grouper import detect_default_font, group_body_pages
from app.services.ooxml_run_stitcher import W_NS, apply_rich_inline_to_paragraph, split_paragraph_preserving_style
from app.services.ooxml_toc_guard import mark_update_fields_if_safe
from app.services.report_view_helper import attach_sentence_ids
from app.services.working_docx_store import _convert_pdf_to_docx, _create_docx_from_text

_P_TAG, _TBL_TAG, _TC_TAG, _TXBX_TAG = f"{{{W_NS}}}p", f"{{{W_NS}}}tbl", f"{{{W_NS}}}tc", f"{{{W_NS}}}txbxContent"


def find_block_element(doc: Any, block_id: str) -> Any | None:
    """Menemukan elemen XML <w:p> atau <w:tbl> yang sesuai dengan block_id OOXML."""
    parts = block_id.split(":")
    if len(parts) == 3 and parts[0] == "body" and parts[2].isdigit():
        idx = int(parts[2])
        tag = _P_TAG if parts[1] == "p" else (_TBL_TAG if parts[1] == "tbl" else "")
        items = [ch for ch in iter_body_blocks(doc.element.body) if ch.tag == tag] if tag else []
        return items[idx] if 0 <= idx < len(items) else None
    if len(parts) == 4 and parts[2] == "p" and parts[1].isdigit() and parts[3].isdigit():
        outer_i, p_i = int(parts[1]), int(parts[3])
        if parts[0] in ("hdr", "ftr"):
            if 0 <= outer_i < len(doc.sections):
                hf = doc.sections[outer_i].header if parts[0] == "hdr" else doc.sections[outer_i].footer
                if hf is not None:
                    ps = hf._element.findall(f".//{_P_TAG}")
                    return ps[p_i] if 0 <= p_i < len(ps) else None
        elif parts[0] == "txbx":
            tbs = _find_skip_fallback(doc.element.body, _TXBX_TAG)
            if 0 <= outer_i < len(tbs):
                ps = tbs[outer_i].findall(_P_TAG)
                return ps[p_i] if 0 <= p_i < len(ps) else None
    return None


def patch_block_in_docx(
    docx_path: Path, block_id: str, clean_html: str, split_paragraphs: list[str] | None = None
) -> tuple[str, bool]:
    """Menambal satu blok paragraf di .working.docx sambil mempertahankan gaya dasar."""
    if block_id.startswith("body:tbl:"):
        return "", False
    doc = docx.Document(str(docx_path))
    p_el = find_block_element(doc, block_id)
    if p_el is None:
        return "", False
    old_text = _para_plain_text(p_el)
    if split_paragraphs and len(split_paragraphs) > 1:
        split_paragraph_preserving_style(p_el, split_paragraphs)
    else:
        apply_rich_inline_to_paragraph(p_el, clean_html)
    doc.save(str(docx_path))
    mark_update_fields_if_safe(docx_path)
    return old_text, True


def apply_rich_inline_to_matching_paragraph(docx_path: Path, old_scope_text: str, rich_html: str) -> bool:
    """Menerapkan HTML inline jika cakupan teks mencakup penuh satu paragraf DOCX."""
    old_norm = " ".join((old_scope_text or "").split())
    if not old_norm:
        return False
    doc = docx.Document(str(docx_path))
    containers = [doc.element.body] + [
        el for sec in doc.sections for hf in (sec.header, sec.footer)
        if (el := getattr(hf, "_element", None)) is not None
    ]
    for box in containers:
        for p_el in box.findall(f".//{_P_TAG}"):
            p_norm = " ".join(_para_plain_text(p_el).split())
            if p_norm and (p_norm == old_norm or (old_norm in p_norm and len(old_norm) >= 0.85 * len(p_norm))):
                apply_rich_inline_to_paragraph(p_el, rich_html)
                doc.save(str(docx_path))
                return True
    return False


def read_table_cell_text(docx_path: Path, tbl_idx: int, row_idx: int, col_idx: int) -> str:
    """Membaca teks polos satu sel tabel DOCX sebelum diperbarui."""
    doc = docx.Document(str(docx_path))
    if not (0 <= tbl_idx < len(doc.tables)):
        return ""
    tbl = doc.tables[tbl_idx]
    if not (0 <= row_idx < len(tbl.rows)) or not (0 <= col_idx < len(tbl.rows[row_idx].cells)):
        return ""
    return "\n".join(_para_plain_text(p) for p in tbl.rows[row_idx].cells[col_idx]._tc.findall(_P_TAG)).strip()


def build_single_table_block(docx_path: Path, tbl_idx: int) -> dict[str, Any] | None:
    """Membangun ulang representasi JSON satu blok tabel dari berkas DOCX."""
    doc = docx.Document(str(docx_path))
    tbl_el = find_block_element(doc, f"body:tbl:{tbl_idx}")
    return _build_table_block(tbl_idx, tbl_el) if tbl_el is not None else None


def restore_single_block_from_source(working_path: Path, src_path: Path, block_id: str) -> tuple[str, str, bool]:
    """Mengembalikan satu blok XML dari berkas sumber asli ke dalam .working.docx."""
    ext = src_path.suffix.lower()
    with tempfile.TemporaryDirectory() as tmp_dir:
        orig_path = src_path
        if ext == ".pdf":
            orig_path = Path(tmp_dir) / "orig.docx"
            if not _convert_pdf_to_docx(src_path, orig_path):
                return "", "", False
        elif ext in (".txt", ".md"):
            orig_path = Path(tmp_dir) / "orig.docx"
            _create_docx_from_text(src_path, orig_path)
        elif ext not in (".docx", ".docm"):
            return "", "", False
        orig_doc = docx.Document(str(orig_path))
    work_doc = docx.Document(str(working_path))
    orig_el, work_el = find_block_element(orig_doc, block_id), find_block_element(work_doc, block_id)
    if orig_el is None or work_el is None:
        return "", "", False
    plain = lambda el: "\n".join(_para_plain_text(p) for tc in el.findall(f".//{_TC_TAG}") for p in tc.findall(_P_TAG)).strip() if el.tag == _TBL_TAG else _para_plain_text(el)  # noqa: E731
    work_text, orig_text = plain(work_el), plain(orig_el)
    work_el.getparent().replace(work_el, copy.deepcopy(orig_el))
    work_doc.save(str(working_path))
    mark_update_fields_if_safe(working_path)
    return work_text, orig_text, True


def load_paginated_blocks(
    working_path: Path, report_id: Any, annotations: list[Any], sentences: list[Any], page: int, page_size: int
) -> dict[str, Any]:
    """Mengindeks blok OOXML, menautkan anotasi heatmap, dan memaginasi blok isi."""
    all_blocks = index_docx_blocks(working_path, report_id)
    enriched = attach_sentence_ids(list(annotations or []), sentences)
    for blk in all_blocks:
        haystack = " ".join(" ".join(str(c.get("text") or "").split()) for row in blk.get("rows", []) for c in row) if blk.get("type") == "table" else " ".join(str(blk.get("text") or "").split())
        blk["annotations"] = [a for a in enriched if isinstance(a, dict) and (snip := " ".join(str(a.get("text_snippet") or "").split())) and snip in haystack]
    headers = [b for b in all_blocks if b["block_id"].startswith("hdr:")]
    footers = [b for b in all_blocks if b["block_id"].startswith("ftr:")]
    body_blocks = [b for b in all_blocks if not b["block_id"].startswith(("hdr:", "ftr:"))]
    pages = group_body_pages(body_blocks, max_blocks=(page_size if page_size < 25 else 45), max_chars=3600)
    return {
        "report_id": report_id, "page": page, "total_pages": max(1, len(pages)), "total_blocks": len(body_blocks),
        "has_working_docx": True, "default_font": detect_default_font(body_blocks),
        "headers": headers, "footers": footers,
        "blocks": pages[page - 1] if 1 <= page <= len(pages) else [],
    }
