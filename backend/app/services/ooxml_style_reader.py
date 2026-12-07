from __future__ import annotations

import html
import re
from typing import Any

from app.services.ooxml_numbering import NumberingTracker
from app.services.ooxml_run_stitcher import W_NS

_ATTR_VAL = f"{{{W_NS}}}val"
_ALIGN_MAP = {"left": "left", "start": "left", "center": "center", "right": "right", "end": "right", "both": "justify", "distribute": "justify"}
_HEX6_RE = re.compile(r"^[0-9A-Fa-f]{6}$")


def _w_on(el: Any, off_vals: tuple[str, ...] = ("0", "false")) -> bool:
    return el is not None and (el.get(_ATTR_VAL) or "").lower() not in off_vals


def _twips_pt(val: str | None) -> float | None:
    try: return round(float(val) / 20.0, 2) if val is not None else None
    except ValueError: return None


def _style_chains(p_elem: Any, doc_obj: Any) -> tuple[list[Any], list[Any], str | None]:
    p_prs, r_prs, sid = [], [], None
    styles_el, p_pr = getattr(getattr(doc_obj, "styles", None), "element", None), p_elem.find(f"{{{W_NS}}}pPr")
    ps = p_pr.find(f"{{{W_NS}}}pStyle") if p_pr is not None else None
    if ps is not None:
        sid = ps.get(_ATTR_VAL)
    if styles_el is not None:
        if (dd := styles_el.find(f"{{{W_NS}}}docDefaults")) is not None:
            if (dp := dd.find(f"{{{W_NS}}}pPrDefault/{{{W_NS}}}pPr")) is not None: p_prs.append(dp)
            if (dr := dd.find(f"{{{W_NS}}}rPrDefault/{{{W_NS}}}rPr")) is not None: r_prs.append(dr)
        by_id = {s.get(f"{{{W_NS}}}styleId"): s for s in styles_el.findall(f"{{{W_NS}}}style") if s.get(f"{{{W_NS}}}styleId")}
        def_sid = next((k for k, s in by_id.items() if s.get(f"{{{W_NS}}}type") == "paragraph" and s.get(f"{{{W_NS}}}default") in ("1", "true")), None)
        cur_sid = sid or def_sid or ("Normal" if "Normal" in by_id else None)
        chain, seen = [], set()
        while cur_sid and cur_sid not in seen and cur_sid in by_id:
            seen.add(cur_sid)
            chain.append(st := by_id[cur_sid])
            cur_sid = bo.get(_ATTR_VAL) if (bo := st.find(f"{{{W_NS}}}basedOn")) is not None else None
        if "Normal" in by_id and "Normal" not in seen and (nr := by_id["Normal"].find(f"{{{W_NS}}}rPr")) is not None:
            r_prs.append(nr)
        for st in reversed(chain):
            if (sp := st.find(f"{{{W_NS}}}pPr")) is not None: p_prs.append(sp)
            if (sr := st.find(f"{{{W_NS}}}rPr")) is not None: r_prs.append(sr)
    if p_pr is not None:
        p_prs.append(p_pr)
        if (pr := p_pr.find(f"{{{W_NS}}}rPr")) is not None: r_prs.append(pr)
    first_rpr = next((r.find(f"{{{W_NS}}}rPr") for r in p_elem.findall(f"{{{W_NS}}}r") if r.find(f"{{{W_NS}}}t") is not None and r.find(f"{{{W_NS}}}rPr") is not None), None)
    if first_rpr is not None: r_prs.append(first_rpr)
    return p_prs, r_prs, sid


def _parse_p_bdr_side(p_bdr: Any, side: str, prev: str | None) -> str | None:
    el = p_bdr.find(f"{{{W_NS}}}{side}")
    if el is None: return prev
    val = (el.get(_ATTR_VAL) or "").lower()
    if val in ("", "none", "nil"): return None
    sz_raw = el.get(f"{{{W_NS}}}sz")
    px = max(1, round((int(sz_raw) if sz_raw and sz_raw.isdigit() else 4) / 6.0))
    bstyle = val if val in ("dotted", "dashed", "double") else "solid"
    cval = (el.get(f"{{{W_NS}}}color") or "").lstrip("#")
    color = f"#{cval.upper()}" if _HEX6_RE.match(cval) else "#14111C"
    return f"{px}px {bstyle} {color}"


def _scan_page_breaks(p_elem: Any) -> tuple[bool, bool]:
    seen_text = br_before = br_after = False
    for el in p_elem.iter():
        tag = el.tag if isinstance(el.tag, str) else ""
        if tag == f"{{{W_NS}}}t" and (el.text or "").strip():
            seen_text = True
        elif tag == f"{{{W_NS}}}br" and (el.get(f"{{{W_NS}}}type") or "").lower() == "page":
            if seen_text: br_after = True
            else: br_before = True
    return (False, True) if (not seen_text and br_before) else (br_before, br_after)


def read_paragraph_style(p_elem: Any, doc_obj: Any = None, numbering: NumberingTracker | None = None) -> dict[str, Any]:
    """Membaca metrik gaya CSS dari pPr, rPr, dan styles.xml paragraf OOXML."""
    p_prs, r_prs, sid = _style_chains(p_elem, doc_obj)
    font_family = font_size = font_weight = font_style = color = None
    for rpr in r_prs:
        if (rf := rpr.find(f"{{{W_NS}}}rFonts")) is not None:
            font_family = rf.get(f"{{{W_NS}}}ascii") or rf.get(f"{{{W_NS}}}hAnsi") or rf.get(f"{{{W_NS}}}cs") or font_family
        if (sz := rpr.find(f"{{{W_NS}}}sz")) is not None and sz.get(_ATTR_VAL):
            try: font_size = round(float(sz.get(_ATTR_VAL)) / 2.0, 2)
            except ValueError: pass
        if (b_el := rpr.find(f"{{{W_NS}}}b")) is not None: font_weight = "700" if _w_on(b_el) else "400"
        if (i_el := rpr.find(f"{{{W_NS}}}i")) is not None: font_style = "italic" if _w_on(i_el) else None
        if (col := rpr.find(f"{{{W_NS}}}color")) is not None:
            cval = (col.get(_ATTR_VAL) or "").lstrip("#")
            if _HEX6_RE.match(cval): color = f"#{cval.upper()}"
            elif cval.lower() == "auto": color = None
    if font_family is None:
        for r in p_elem.findall(f".//{{{W_NS}}}r"):
            if r.find(f"{{{W_NS}}}t") is not None and (rpr := r.find(f"{{{W_NS}}}rPr")) is not None and (rf := rpr.find(f"{{{W_NS}}}rFonts")) is not None:
                if (ff := rf.get(f"{{{W_NS}}}ascii") or rf.get(f"{{{W_NS}}}hAnsi") or rf.get(f"{{{W_NS}}}cs")):
                    font_family = ff
                    break
    align = ml = mr = ti = mt = mb = lh = lh_raw = num_pr = b_top = b_bot = None
    pbb = tab_leader = False
    for ppr in p_prs:
        if (jc := ppr.find(f"{{{W_NS}}}jc")) is not None: align = _ALIGN_MAP.get((jc.get(_ATTR_VAL) or "").lower(), align)
        if (ind := ppr.find(f"{{{W_NS}}}ind")) is not None:
            if (v := ind.get(f"{{{W_NS}}}left") or ind.get(f"{{{W_NS}}}start")) is not None: ml = _twips_pt(v)
            if (v := ind.get(f"{{{W_NS}}}right") or ind.get(f"{{{W_NS}}}end")) is not None: mr = _twips_pt(v)
            if (v := ind.get(f"{{{W_NS}}}hanging")) is not None and (pt := _twips_pt(v)) is not None: ti = -pt
            elif (v := ind.get(f"{{{W_NS}}}firstLine")) is not None: ti = _twips_pt(v)
        if (sp := ppr.find(f"{{{W_NS}}}spacing")) is not None:
            if (v := sp.get(f"{{{W_NS}}}before")) is not None: mt = _twips_pt(v)
            if (v := sp.get(f"{{{W_NS}}}after")) is not None: mb = _twips_pt(v)
            if (v := sp.get(f"{{{W_NS}}}line")) is not None: lh_raw = (v, (sp.get(f"{{{W_NS}}}lineRule") or "auto").lower())
        if (pb_el := ppr.find(f"{{{W_NS}}}pageBreakBefore")) is not None: pbb = _w_on(pb_el)
        if (np := ppr.find(f"{{{W_NS}}}numPr")) is not None: num_pr = np
        if (pb := ppr.find(f"{{{W_NS}}}pBdr")) is not None:
            b_top, b_bot = _parse_p_bdr_side(pb, "top", b_top), _parse_p_bdr_side(pb, "bottom", b_bot)
        if any((tb.get(f"{{{W_NS}}}leader") or "").lower() not in ("", "none") for tb in ppr.findall(f"{{{W_NS}}}tabs/{{{W_NS}}}tab")): tab_leader = True
    br_before, br_after = _scan_page_breaks(p_elem)
    if lh_raw:
        try: lh = round(float(lh_raw[0]) / 240.0, 2) if lh_raw[1] == "auto" else round((float(lh_raw[0]) / 20.0) / (font_size or 12.0), 2)
        except ValueError: pass
    lprefix = numbering.next_prefix(num_pr, sid) if numbering is not None else (NumberingTracker(doc_obj).next_prefix(num_pr, sid) if num_pr is not None else None)
    return {
        "fontFamily": font_family, "fontSizePt": font_size, "fontWeight": font_weight,
        "fontStyle": font_style, "color": color, "textAlign": align,
        "marginLeftPt": ml, "marginRightPt": mr, "textIndentPt": ti, "marginTopPt": mt, "marginBottomPt": mb,
        "lineHeight": lh, "pageBreakBefore": pbb or br_before, "pageBreakAfter": br_after,
        "listPrefix": lprefix, "hasTabLeader": tab_leader, "borderTop": b_top, "borderBottom": b_bot,
    }


def paragraph_runs_to_html(p_elem: Any) -> str:
    """Mengubah run teks paragraf OOXML menjadi HTML inline (b/i/u dan warna)."""
    out: list[str] = []
    runs = [s for c in p_elem for s in ([c] if c.tag == f"{{{W_NS}}}r" else (list(c) if c.tag == f"{{{W_NS}}}hyperlink" else [])) if s.tag == f"{{{W_NS}}}r"]
    for r in runs:
        raw = "".join((ch.text or "") if ch.tag == f"{{{W_NS}}}t" else ("\t" if ch.tag == f"{{{W_NS}}}tab" else ("\n" if ch.tag in (f"{{{W_NS}}}br", f"{{{W_NS}}}cr") else "")) for ch in r)
        if not raw: continue
        seg = html.escape(raw, quote=False).replace("\n", "<br/>")
        if (rpr := r.find(f"{{{W_NS}}}rPr")) is not None:
            if _w_on(rpr.find(f"{{{W_NS}}}u"), ("none", "0", "false")): seg = f"<u>{seg}</u>"
            if _w_on(rpr.find(f"{{{W_NS}}}i")): seg = f"<i>{seg}</i>"
            if _w_on(rpr.find(f"{{{W_NS}}}b")): seg = f"<b>{seg}</b>"
            col = rpr.find(f"{{{W_NS}}}color")
            cval = (col.get(_ATTR_VAL) or "").lstrip("#") if col is not None else ""
            if _HEX6_RE.match(cval): seg = f'<span style="color:#{cval.upper()}">{seg}</span>'
        out.append(seg)
    return "".join(out)
