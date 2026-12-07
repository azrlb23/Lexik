from __future__ import annotations

import copy
from html.parser import HTMLParser
from pathlib import Path
import re
from typing import Any

import docx
from lxml import etree

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"
_R_TAG, _T_TAG, _P_TAG = f"{{{W_NS}}}r", f"{{{W_NS}}}t", f"{{{W_NS}}}p"
_PPR_TAG, _RPR_TAG, _HYPERLINK_TAG = f"{{{W_NS}}}pPr", f"{{{W_NS}}}rPr", f"{{{W_NS}}}hyperlink"
_VISUAL = frozenset({f"{{{W_NS}}}drawing", f"{{{W_NS}}}pict"})
_PROTECTED = _VISUAL | frozenset({f"{{{W_NS}}}fldChar", f"{{{W_NS}}}instrText"})


class _InlineHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.flags: dict[str, int] = {"b": 0, "i": 0, "u": 0}
        self.segs: list[tuple[str, bool, bool, bool]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        key = "b" if t in ("b", "strong") else ("i" if t in ("i", "em") else ("u" if t == "u" else ""))
        if key: self.flags[key] += 1
        elif t == "br": self.segs.append(("\n", self.flags["b"] > 0, self.flags["i"] > 0, self.flags["u"] > 0))

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        key = "b" if t in ("b", "strong") else ("i" if t in ("i", "em") else ("u" if t == "u" else ""))
        if key and self.flags[key]: self.flags[key] -= 1

    def handle_data(self, data: str) -> None:
        if not data: return
        flags = (self.flags["b"] > 0, self.flags["i"] > 0, self.flags["u"] > 0)
        self.segs.extend((seg, *flags) for seg in re.split(r"([\n\t])", data) if seg)


def _is_protected(r_el: Any) -> bool:
    return any(ch.tag in _PROTECTED for ch in r_el)

def _has_visual(el: Any) -> bool:
    return any(ch.tag in _VISUAL for ch in el.iter())

def _iter_text_runs(p_el: Any) -> list[Any]:
    runs: list[Any] = []
    for ch in p_el:
        if ch.tag == _R_TAG and not _is_protected(ch) and ch.find(_T_TAG) is not None: runs.append(ch)
        elif ch.tag == _HYPERLINK_TAG:
            runs.extend(s for s in ch if s.tag == _R_TAG and not _is_protected(s) and s.find(_T_TAG) is not None)
    return runs


def stitch_replace_in_paragraph(p_elem: Any, old_text: str, new_text: str) -> bool:
    """Mengganti rentang teks lintas-run tanpa merusak rPr, drawing, pict, atau field."""
    if not old_text: return False
    entries, pos = [], 0
    for r in _iter_text_runs(p_elem):
        for t in r.findall(_T_TAG):
            txt = t.text or ""
            entries.append((t, txt, pos, pos + len(txt)))
            pos += len(txt)
    if not entries: return False
    full = "".join(e[1] for e in entries)
    idx = full.find(old_text)
    if idx != -1: m_start, m_end = idx, idx + len(old_text)
    else:
        tokens = old_text.strip().split()
        m = re.search(r"\s+".join(re.escape(tok) for tok in tokens), full) if tokens else None
        if not m: return False
        m_start, m_end = m.start(), m.end()
    si = next(i for i, e in enumerate(entries) if e[3] > m_start)
    ei = max(i for i, e in enumerate(entries) if e[2] < m_end)
    entries[si][0].text = entries[si][1][: m_start - entries[si][2]] + new_text + entries[ei][1][m_end - entries[ei][2] :]
    entries[si][0].set(_XML_SPACE, "preserve")
    for k in range(si + 1, ei + 1): entries[k][0].text = ""
    return True


def _extract_base_rpr(p_elem: Any) -> Any:
    for r in _iter_text_runs(p_elem):
        if (rpr := r.find(_RPR_TAG)) is not None: return copy.deepcopy(rpr)
    return None

def _build_run(text: str, bold: bool, italic: bool, underline: bool, base_rpr: Any) -> Any:
    r = etree.Element(_R_TAG)
    rpr = copy.deepcopy(base_rpr) if base_rpr is not None else etree.Element(_RPR_TAG)
    for tag in (f"{{{W_NS}}}b", f"{{{W_NS}}}i", f"{{{W_NS}}}u"):
        for old in rpr.findall(tag): rpr.remove(old)
    if bold: etree.SubElement(rpr, f"{{{W_NS}}}b")
    if italic: etree.SubElement(rpr, f"{{{W_NS}}}i")
    if underline: etree.SubElement(rpr, f"{{{W_NS}}}u").set(f"{{{W_NS}}}val", "single")
    if len(rpr) > 0: r.append(rpr)
    if text == "\n": etree.SubElement(r, f"{{{W_NS}}}br")
    elif text == "\t": etree.SubElement(r, f"{{{W_NS}}}tab")
    else:
        t = etree.SubElement(r, _T_TAG)
        t.text = text
        t.set(_XML_SPACE, "preserve")
    return r

def apply_rich_inline_to_paragraph(p_elem: Any, rich_html: str, base_rpr: Any = None) -> None:
    """Menerapkan HTML inline (b/i/u) ke paragraf sambil menjaga gambar dan rPr dasar."""
    rpr = base_rpr if base_rpr is not None else _extract_base_rpr(p_elem)
    parser = _InlineHTMLParser()
    parser.feed(rich_html or "")
    parser.close()
    targets = [c for c in p_elem if (c.tag == _R_TAG and not _is_protected(c)) or (c.tag == _HYPERLINK_TAG and (not _has_visual(c) or any(s.tag == _R_TAG and not _is_protected(s) for s in c)))]
    ins = list(p_elem).index(targets[0]) if targets else (1 if p_elem.find(_PPR_TAG) is not None else 0)
    for c in targets:
        if c.tag == _HYPERLINK_TAG and _has_visual(c):
            for s in [r for r in c if r.tag == _R_TAG and not _is_protected(r)]: c.remove(s)
        else: p_elem.remove(c)
    for offset, seg in enumerate(parser.segs):
        p_elem.insert(ins + offset, _build_run(*seg, rpr))

def split_paragraph_preserving_style(p_elem: Any, html_parts: list[str]) -> None:
    """Memecah paragraf menjadi beberapa paragraf baru sambil mewarisi pPr dan rPr dasar."""
    if not html_parts: return
    base_rpr = _extract_base_rpr(p_elem)
    apply_rich_inline_to_paragraph(p_elem, html_parts[0], base_rpr=base_rpr)
    prev = p_elem
    for part in html_parts[1:]:
        new_p = copy.deepcopy(p_elem)
        for ch in list(new_p):
            if ch.tag != _PPR_TAG: new_p.remove(ch)
        prev.addnext(new_p)
        apply_rich_inline_to_paragraph(new_p, part, base_rpr=base_rpr)
        prev = new_p

def patch_sentence_in_docx(docx_path: Path, old_text: str, new_text: str) -> bool:
    """Menambal kalimat pada body, header, dan footer berkas DOCX secara bedah XML."""
    doc = docx.Document(str(docx_path))
    containers = [doc._body._element]
    seen = {id(doc._body._element)}
    for sec in doc.sections:
        for hf in (sec.header, sec.footer):
            if (el := getattr(hf, "_element", None)) is not None and id(el) not in seen:
                seen.add(id(el))
                containers.append(el)
    for box in containers:
        for p in box.findall(f".//{_P_TAG}"):
            if stitch_replace_in_paragraph(p, old_text, new_text):
                doc.save(str(docx_path))
                return True
    return False
