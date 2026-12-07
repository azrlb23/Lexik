from __future__ import annotations

import re
from typing import Any

from app.services.ooxml_run_stitcher import W_NS

_ATTR_VAL = f"{{{W_NS}}}val"
_LVL_REF_RE = re.compile(r"%([1-9])")
_ROMAN = ((1000, "m"), (900, "cm"), (500, "d"), (400, "cd"), (100, "c"), (90, "xc"), (50, "l"), (40, "xl"), (10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i"))


def _to_roman(n: int) -> str:
    out: list[str] = []
    for val, sym in _ROMAN:
        while n >= val:
            out.append(sym)
            n -= val
    return "".join(out) or "i"


def _format_num_token(fmt: str, n: int) -> str:
    if fmt == "lowerLetter": return chr(96 + ((n - 1) % 26) + 1)
    if fmt == "upperLetter": return chr(64 + ((n - 1) % 26) + 1)
    if fmt == "lowerRoman": return _to_roman(n)
    if fmt == "upperRoman": return _to_roman(n).upper()
    return str(n)


def format_list_counter(fmt: str, n: int) -> str | None:
    """Memformat nomor urut daftar OOXML sesuai numFmt."""
    if fmt == "bullet": return "\u2022 "
    if fmt == "none": return None
    return f"{_format_num_token(fmt, n)}. "


def _parse_lvl_meta(lv: Any) -> tuple[str, str | None, int]:
    fmt_el = lv.find(f"{{{W_NS}}}numFmt")
    lt_el = lv.find(f"{{{W_NS}}}lvlText")
    st_el = lv.find(f"{{{W_NS}}}start")
    fmt = (fmt_el.get(_ATTR_VAL) or "decimal") if fmt_el is not None else "decimal"
    lvl_text = lt_el.get(_ATTR_VAL) if lt_el is not None else None
    st_raw = st_el.get(_ATTR_VAL) if st_el is not None else None
    start = int(st_raw) if st_raw and st_raw.lstrip("-").isdigit() else 1
    return fmt, lvl_text, start


def parse_numbering_map(doc_obj: Any) -> dict[str, dict[str, tuple[str, str | None, int]]]:
    """Memetakan numId -> {ilvl: (numFmt, lvlText, start)} dari word/numbering.xml."""
    try:
        num_el = getattr(getattr(getattr(doc_obj, "part", None), "numbering_part", None), "element", None)
    except Exception:  # noqa: BLE001
        return {}
    if num_el is None: return {}
    abs_map = {
        aid: {(lv.get(f"{{{W_NS}}}ilvl") or "0"): _parse_lvl_meta(lv) for lv in ab.findall(f"{{{W_NS}}}lvl")}
        for ab in num_el.findall(f"{{{W_NS}}}abstractNum") if (aid := ab.get(f"{{{W_NS}}}abstractNumId"))
    }
    out: dict[str, dict[str, tuple[str, str | None, int]]] = {}
    for n_el in num_el.findall(f"{{{W_NS}}}num"):
        nid, aref = n_el.get(f"{{{W_NS}}}numId"), n_el.find(f"{{{W_NS}}}abstractNumId")
        if nid and aref is not None and (aid := aref.get(_ATTR_VAL)) in abs_map:
            out[nid] = dict(abs_map[aid])
    return out


class NumberingTracker:
    """Melacak penghitung penomoran daftar berurutan dan multi-level di sepanjang dokumen."""

    def __init__(self, doc_obj: Any) -> None:
        self.num_map = parse_numbering_map(doc_obj)
        self.counters: dict[tuple[str, str], int] = {}

    def next_prefix(self, num_pr: Any, style_id: str | None = None) -> str | None:
        """Mengembalikan awalan daftar (1., 1.1., a., atau bullet) untuk paragraf saat ini."""
        low = (style_id or "").lower()
        is_hd = low.startswith(("heading", "title", "subtitle")) or "heading" in low
        nid_el = num_pr.find(f"{{{W_NS}}}numId") if num_pr is not None else None
        num_id = nid_el.get(_ATTR_VAL) if nid_el is not None else None
        if not num_id or num_id == "0":
            if is_hd: self.counters.clear()
            return None
        if is_hd:
            for k in [k for k in self.counters if k[0] != num_id]: del self.counters[k]
        il_el = num_pr.find(f"{{{W_NS}}}ilvl")
        ilvl = il_el.get(_ATTR_VAL) if il_el is not None else "0"
        lv_map = self.num_map.get(num_id, {})
        fmt, lvl_text, start = lv_map.get(ilvl, ("decimal", None, 1))
        if fmt == "bullet": return "\u2022 "
        if fmt == "none": return None
        cur_lv = int(ilvl) if ilvl.isdigit() else 0
        for k in [k for k in self.counters if k[0] == num_id and (int(k[1]) if k[1].isdigit() else 0) > cur_lv]:
            del self.counters[k]
        n = self.counters.get((num_id, ilvl), start - 1) + 1
        self.counters[(num_id, ilvl)] = n
        if lvl_text == "": return None
        if lvl_text is not None:
            def _sub(m: re.Match[str]) -> str:
                lv_k = str(int(m.group(1)) - 1)
                lv_fmt, _, lv_start = lv_map.get(lv_k, ("decimal", None, 1))
                return _format_num_token(lv_fmt, self.counters.get((num_id, lv_k), lv_start))
            return f"{_LVL_REF_RE.sub(_sub, lvl_text)} "
        return format_list_counter(fmt, n)
