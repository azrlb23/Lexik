"""Blok baris di dalam bagian: judul, baris tabel, keterangan tabel dan gambar."""
from __future__ import annotations

from dataclasses import dataclass

from app.engine.section_layout import TOC_TYPES, classify
from app.engine.section_lines import LineRecord
from app.engine.section_signals import (
    is_figure_caption,
    is_table_caption,
    is_toc_entry,
    word_count,
)
from app.engine.section_types import SectionType as S

_MAX_ROW_WORDS = 8
_END_PUNCT = (".", "?", "!", ",", ";", ":")


@dataclass(frozen=True)
class SectionSpan:
    start: int
    end: int
    type: S
    confidence: float


def _row_like(rec: LineRecord, cap: LineRecord, body: float | None, lines, i) -> bool:
    """Baris tabel tanpa garis (PDF): pendek, tanpa tanda baca akhir, sehalaman."""
    teks = rec.text
    if rec.page != cap.page or teks.endswith(_END_PUNCT) or word_count(teks) > _MAX_ROW_WORDS:
        return False
    if teks[:1].islower() or ", " in teks:  # ciri kalimat isi yang terbungkus
        return False
    if is_table_caption(teks) or is_figure_caption(teks) or classify(lines, i, body):
        return False
    return rec.size is None or body is None or rec.size <= body * 1.02


def _unruled_rows(lines: list[LineRecord], c: int, body: float | None) -> list[int]:
    if c + 1 >= len(lines) or lines[c + 1].is_table_row:
        return []
    baris: list[int] = []
    for i in range(c + 1, min(len(lines), c + 41)):
        if not _row_like(lines[i], lines[c], body, lines, i):
            break
        baris.append(i)
    sel = [lines[i].text for i in baris]
    mirip_sel = any(any(c.isdigit() for c in t) for t in sel) or all(word_count(t) <= 4 for t in sel)
    return baris if len(baris) >= 2 and mirip_sel else []


def _caption_text(lines: list[LineRecord], i: int) -> str:
    """Gabung baris lanjutan (huruf kecil, tanpa jeda) agar kalimat isi terbungkus tidak lolos."""
    teks = lines[i].text
    for j in range(i + 1, min(len(lines), i + 4)):
        rec = lines[j]
        if rec.blank_before or rec.page != lines[i].page or not rec.text[:1].islower():
            break
        teks += " " + rec.text
        if rec.text.endswith(_END_PUNCT):
            break
    return teks


def _type_per_line(lines: list[LineRecord], sections: list[SectionSpan]) -> list[S]:
    hasil, k = [], 0
    for rec in lines:
        while k + 1 < len(sections) and rec.start >= sections[k].end:
            k += 1
        hasil.append(sections[k].type)
    return hasil


def build_blocks(
    lines: list[LineRecord], sections: list[SectionSpan], judul: list[tuple], body: float | None
) -> list[SectionSpan]:
    label: dict[int, tuple[S, float]] = {i: (S.JUDUL_BAGIAN, c) for i, c in judul}
    tipe = _type_per_line(lines, sections)
    for i, rec in enumerate(lines):
        if rec.is_table_row:
            label[i] = (S.TABEL_ISI, 1.0)
        elif i in label or tipe[i] in TOC_TYPES or tipe[i] == S.COVER or is_toc_entry(rec.text):
            continue
        elif is_figure_caption(rec.text) and is_figure_caption(_caption_text(lines, i)):
            label[i] = (S.GAMBAR_KETERANGAN, 1.0)
        elif is_table_caption(rec.text) and is_table_caption(_caption_text(lines, i)):
            label[i] = (S.TABEL_KETERANGAN, 1.0)
            for j in _unruled_rows(lines, i, body):
                label.setdefault(j, (S.TABEL_ISI, 0.7))
    return [
        SectionSpan(lines[i].start, lines[i].end, t, c) for i, (t, c) in sorted(label.items())
    ]
