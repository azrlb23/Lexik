from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import docx

from app.core.config import settings
from app.services.document_html_extractor import sign_asset_url
from app.services.ooxml_numbering import NumberingTracker
from app.services.ooxml_run_stitcher import W_NS
from app.services.ooxml_style_reader import paragraph_runs_to_html, read_paragraph_style

_MC_NS = "http://schemas.openxmlformats.org/markup-compatibility/2006"
_WP_NS = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
_A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
_R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
_IMG_EXTS = frozenset({"png", "jpg", "jpeg", "gif", "webp"})


def _iter_active(el: Any) -> Any:
    if getattr(el, "tag", None) == f"{{{_MC_NS}}}AlternateContent":
        has_c = any(getattr(c, "tag", None) == f"{{{_MC_NS}}}Choice" for c in el)
        return [c for c in el if not (has_c and getattr(c, "tag", None) == f"{{{_MC_NS}}}Fallback")]
    return el


def _para_plain_text(node: Any) -> str:
    chunks: list[str] = []
    def _walk(el: Any) -> None:
        tag = el.tag if isinstance(el.tag, str) else ""
        if tag == f"{{{W_NS}}}txbxContent": return
        if tag in (f"{{{W_NS}}}t", f"{{{_M_NS}}}t") and el.text: chunks.append(el.text)
        elif tag == f"{{{W_NS}}}tab": chunks.append("\t")
        elif tag in (f"{{{W_NS}}}br", f"{{{W_NS}}}cr"): chunks.append("\n")
        for c in _iter_active(el): _walk(c)
    _walk(node)
    return "".join(chunks).strip()


def _find_skip_fallback(el: Any, target_tag: str, stop_tag: str | None = None) -> list[Any]:
    out: list[Any] = []
    def _walk(cur: Any) -> None:
        tag = cur.tag if isinstance(cur.tag, str) else ""
        if stop_tag and tag == stop_tag: return
        if tag == target_tag: out.append(cur)
        else:
            for c in _iter_active(cur): _walk(c)
    _walk(el)
    return out


def _extract_images(p_el: Any, part: Any, report_id: Any, assets_dir: Path, counter: list[int]) -> list[dict[str, Any]]:
    images: list[dict[str, Any]] = []
    rel_parts = getattr(part, "related_parts", {}) if part is not None else {}
    for drw in _find_skip_fallback(p_el, f"{{{W_NS}}}drawing", stop_tag=f"{{{W_NS}}}txbxContent"):
        blip = drw.find(f".//{{{_A_NS}}}blip")
        rid_attr = blip.get(f"{{{_R_NS}}}embed") if blip is not None else None
        img_part = rel_parts.get(rid_attr) if rid_attr else None
        if img_part is None or not getattr(img_part, "blob", None): continue
        counter[0] += 1
        ext = Path(str(getattr(img_part, "partname", ""))).suffix.lstrip(".").lower()
        fname = f"img_{counter[0]}.{ext if ext in _IMG_EXTS else 'png'}"
        assets_dir.mkdir(parents=True, exist_ok=True)
        (assets_dir / fname).write_bytes(img_part.blob)
        ext_el = drw.find(f".//{{{_WP_NS}}}extent")
        cx, cy = (ext_el.get("cx"), ext_el.get("cy")) if ext_el is not None else (None, None)
        w_px = max(1, round(int(cx) / 9525.0)) if cx and cx.isdigit() else None
        h_px = max(1, round(int(cy) / 9525.0)) if cy and cy.isdigit() else None
        images.append({"src": sign_asset_url(report_id, fname), "widthPx": w_px, "heightPx": h_px})
    return images


def iter_body_blocks(container: Any) -> Iterator[Any]:
    """Menghasilkan elemen w:p dan w:tbl secara rekursif termasuk isi w:sdt/w:sdtContent."""
    for child in container:
        local = child.tag.rsplit("}", 1)[-1] if isinstance(child.tag, str) else ""
        if local in ("p", "tbl"): yield child
        elif local == "sdt" and (sc := child.find(f"{{{W_NS}}}sdtContent")) is not None:
            yield from iter_body_blocks(sc)

def _build_para_block(bid: str, p_el: Any, doc: Any, part: Any, rid: Any, adir: Path, cnt: list[int], num: NumberingTracker | None = None) -> dict[str, Any]:
    return {"block_id": bid, "type": "paragraph", "text": _para_plain_text(p_el), "html": paragraph_runs_to_html(p_el), "style": read_paragraph_style(p_el, doc, numbering=num), "images": _extract_images(p_el, part, rid, adir, cnt)}


def _build_table_block(tbl_idx: int, tbl_el: Any) -> dict[str, Any]:
    grid = tbl_el.find(f"{{{W_NS}}}tblGrid")
    widths = [int(gc.get(f"{{{W_NS}}}w")) for gc in (grid.findall(f"{{{W_NS}}}gridCol") if grid is not None else []) if (gc.get(f"{{{W_NS}}}w") or "").isdigit()]
    rows_el = tbl_el.findall(f"{{{W_NS}}}tr")
    max_cols = max((len(tr.findall(f"{{{W_NS}}}tc")) for tr in rows_el), default=1)
    tot = sum(widths)
    col_pct = [round(w * 100.0 / tot, 2) for w in widths] if tot > 0 else [round(100.0 / max_cols, 2)] * max_cols
    rows_data: list[list[dict[str, Any]]] = []
    for r_i, tr in enumerate(rows_el):
        tr_pr = tr.find(f"{{{W_NS}}}trPr")
        is_hdr = (tr_pr is not None and tr_pr.find(f"{{{W_NS}}}tblHeader") is not None) or r_i == 0
        row_cells: list[dict[str, Any]] = []
        for c_i, tc in enumerate(tr.findall(f"{{{W_NS}}}tc")):
            tc_pr = tc.find(f"{{{W_NS}}}tcPr")
            shd = tc_pr.find(f"{{{W_NS}}}shd") if tc_pr is not None else None
            fill = (shd.get(f"{{{W_NS}}}fill") or "").lstrip("#") if shd is not None else ""
            bg_hex = f"#{fill.upper()}" if fill and fill.lower() not in ("auto", "none") else None
            gs = tc_pr.find(f"{{{W_NS}}}gridSpan") if tc_pr is not None else None
            cspan = int(gs.get(f"{{{W_NS}}}val")) if gs is not None and (gs.get(f"{{{W_NS}}}val") or "").isdigit() else 1
            ps = tc.findall(f"{{{W_NS}}}p")
            row_cells.append({"row": r_i, "col": c_i, "text": "\n".join(_para_plain_text(p) for p in ps).strip(), "html": "<br/>".join(h for p in ps if (h := paragraph_runs_to_html(p))), "bgHex": bg_hex, "colspan": cspan, "isHeader": is_hdr})
        rows_data.append(row_cells)
    return {"block_id": f"body:tbl:{tbl_idx}", "type": "table", "colWidthsPct": col_pct, "rows": rows_data}


def _collect_hf(doc: Any, kind: str, report_id: Any, assets_dir: Path, cnt: list[int]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for s_i, sec in enumerate(doc.sections):
        hf = sec.header if kind == "hdr" else sec.footer
        if hf and (s_i == 0 or not hf.is_linked_to_previous):
            for p_i, p in enumerate(hf._element.findall(f".//{{{W_NS}}}p")):
                blk = _build_para_block(f"{kind}:{s_i}:p:{p_i}", p, doc, hf.part, report_id, assets_dir, cnt)
                st = blk["style"]
                if blk["text"] or blk["images"] or st.get("borderTop") or st.get("borderBottom") or st.get("pageBreakBefore") or st.get("pageBreakAfter"):
                    out.append(blk)
    return out


def index_docx_blocks(docx_path: Path, report_id: Any) -> list[dict[str, Any]]:
    """Mengindeks blok OOXML (header, body paragraf/tabel, textbox, footer) beserta metrik CSS."""
    doc = docx.Document(str(docx_path))
    assets_dir = Path(settings.UPLOAD_DIR) / f"{Path(str(report_id)).name}_assets"
    cnt, numbering = [0], NumberingTracker(doc)
    blocks = _collect_hf(doc, "hdr", report_id, assets_dir, cnt)
    p_idx = t_idx = 0
    for child in iter_body_blocks(doc.element.body):
        local = child.tag.rsplit("}", 1)[-1]
        if local == "p":
            blocks.append(_build_para_block(f"body:p:{p_idx}", child, doc, doc.part, report_id, assets_dir, cnt, numbering))
            p_idx += 1
        elif local == "tbl":
            blocks.append(_build_table_block(t_idx, child))
            t_idx += 1
    for x_i, tb in enumerate(_find_skip_fallback(doc.element.body, f"{{{W_NS}}}txbxContent")):
        for p_i, p in enumerate(tb.findall(f"{{{W_NS}}}p")):
            blocks.append(_build_para_block(f"txbx:{x_i}:p:{p_i}", p, doc, doc.part, report_id, assets_dir, cnt))
    blocks.extend(_collect_hf(doc, "ftr", report_id, assets_dir, cnt))
    return blocks
