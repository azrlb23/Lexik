"""Klasifikasi baris judul: judul bab, judul bagian, sub-judul, dan judul tebal umum."""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, replace

from app.engine.section_lines import LineRecord
from app.engine.section_signals import (
    has_format_evidence,
    heading_evidence,
    is_all_caps,
    is_figure_caption,
    is_table_caption,
    is_toc_entry,
    word_count,
)
from app.engine.section_types import HEADING_PATTERNS, SectionType, match_heading

_CHAPTER = re.compile(r"^(?:bab|chapter)\s+([ivxlc]+|\d+)\b\s*[.:\-]?\s*(.*)$", re.I)
_DOTTED_SUB = re.compile(r"^\d+(?:\.\d+)+\.?\s+(\S)")
_LETTER_SUB = re.compile(r"^[A-Za-z][.)]\s+(\S)")
_END_PUNCT = (".", "?", "!", ",", ";", ":")
MAIN_TYPES = (
    SectionType.PENDAHULUAN, SectionType.TINJAUAN_PUSTAKA, SectionType.METODE,
    SectionType.HASIL_PEMBAHASAN, SectionType.KESIMPULAN,
)
TOC_TYPES = frozenset({
    SectionType.DAFTAR_ISI, SectionType.DAFTAR_TABEL,
    SectionType.DAFTAR_GAMBAR, SectionType.DAFTAR_LAMPIRAN,
})
_KEYWORDS = {t: re.compile(rf"\b(?:{HEADING_PATTERNS[t].pattern})\b") for t in MAIN_TYPES}


@dataclass(frozen=True)
class Heading:
    index: int
    kind: str  # "chapter", "top", "sub", "generic"
    type: SectionType | None
    confidence: float
    key: str
    extra: tuple[int, ...] = ()


def body_size(lines: list[LineRecord]) -> float | None:
    """Ukuran huruf isi: ukuran dengan jumlah karakter terbanyak."""
    bobot: Counter[float] = Counter()
    for r in lines:
        if r.size is not None and not r.is_table_row:
            bobot[r.size] += len(r.text)
    return bobot.most_common(1)[0][0] if bobot else None


def normalize_bold(lines: list[LineRecord]) -> list[LineRecord]:
    """Bila sebagian besar karakter tebal, ketebalan bukan bukti judul."""
    diketahui = [r for r in lines if r.bold is not None and not r.is_table_row]
    tebal = sum(len(r.text) for r in diketahui if r.bold)
    if diketahui and tebal > 0.5 * sum(len(r.text) for r in diketahui):
        return [replace(r, bold=None) if r.bold is not None else r for r in lines]
    return lines


def keyword_type(title: str) -> SectionType | None:
    """Tipe bab dari kata kunci di judul bab tak baku; ragu (nol atau banyak) berarti None."""
    kena = [t for t, pola in _KEYWORDS.items() if pola.search(title.lower())]
    return kena[0] if len(kena) == 1 else None


def _key(text: str) -> str:
    return " ".join(re.sub(r"[^a-z ]+", " ", text.lower()).split())


def _heading_like(rec: LineRecord, body: float | None) -> bool:
    teks = rec.text
    if rec.is_table_row or is_toc_entry(teks) or teks.endswith(_END_PUNCT):
        return False
    if is_table_caption(teks) or is_figure_caption(teks) or word_count(teks) > 12:
        return False
    return heading_evidence(rec, body) >= 0.5


def _confidence(rec: LineRecord, body: float | None) -> float:
    return 1.0 if has_format_evidence(rec, body) else 0.7


def _chapter(lines: list[LineRecord], i: int, body: float | None, m: re.Match) -> Heading | None:
    rec = lines[i]
    if not (has_format_evidence(rec, body) or is_all_caps(rec.text)):
        return None
    conf = _confidence(rec, body)
    key = "bab " + m.group(1).lower()
    judul, extra = m.group(2), ()
    if not judul and i + 1 < len(lines) and _heading_like(lines[i + 1], body):
        judul, extra = lines[i + 1].text, (i + 1,)
    if not judul:
        return Heading(i, "chapter", None, conf, key, extra)
    tipe = match_heading(judul)
    if tipe not in MAIN_TYPES:
        tipe, conf = keyword_type(judul), 0.7
    return Heading(i, "chapter", tipe, conf, key, extra)


def classify(lines: list[LineRecord], i: int, body: float | None) -> Heading | None:
    """Tentukan apakah baris ke-i adalah judul, dan jenisnya."""
    rec = lines[i]
    if not _heading_like(rec, body):
        return None
    teks, conf = rec.text, _confidence(rec, body)
    m = _CHAPTER.match(teks)
    if m:
        return _chapter(lines, i, body, m)
    sub = _DOTTED_SUB.match(teks)
    if sub:  # sub-judul bernomor tidak pernah membuka bagian baru
        return Heading(i, "sub", None, conf, _key(teks)) if sub.group(1).isupper() else None
    tipe = match_heading(teks)
    if tipe is not None:
        return Heading(i, "top", tipe, conf, _key(teks))
    sub = _LETTER_SUB.match(teks)
    if sub:
        return Heading(i, "sub", None, conf, _key(teks)) if sub.group(1).isupper() else None
    umum_ok = word_count(teks) <= 8 and teks[0].isupper() and ":" not in teks
    if has_format_evidence(rec, body) and umum_ok:  # judul tebal tanpa kata kunci
        return Heading(i, "generic", None, conf, _key(teks))
    return None


def find_headings(lines: list[LineRecord], body: float | None) -> list[Heading]:
    hasil: list[Heading] = []
    lewati: set[int] = set()
    for i in range(len(lines)):
        if i in lewati:
            continue
        h = classify(lines, i, body)
        if h is not None:
            hasil.append(h)
            lewati.update(h.extra)
    return hasil
