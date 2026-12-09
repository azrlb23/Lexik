"""Pendeteksi bagian dokumen: peta rentang bagian dan blok dari catatan baris."""
from __future__ import annotations

import bisect
import logging
from dataclasses import dataclass

from app.engine.section_blocks import SectionSpan, build_blocks
from app.engine.section_layout import body_size, find_headings, normalize_bold
from app.engine.section_lines import LineRecord, StructuredText
from app.engine.section_plan import Boundary, add_reference_bounds, plan_bounds
from app.engine.section_signals import is_sentence, word_count
from app.engine.section_types import SectionType as S

logger = logging.getLogger(__name__)
__all__ = ["SectionMap", "SectionSpan", "detect_sections", "label_at"]


@dataclass(frozen=True)
class SectionMap:
    sections: list[SectionSpan]
    blocks: list[SectionSpan]


def _cover_like(rec: LineRecord) -> bool:
    return word_count(rec.text) <= 15 and not is_sentence(rec.text)


def _prefix(lines: list[LineRecord], first: int) -> list[SectionSpan]:
    """Teks sebelum judul pertama: halaman 1 menjadi COVER bila semua barisnya pendek."""
    awal = [r for r in lines[:first] if r.page in (None, 1)]
    ujung = lines[first].start
    batas = lines[len(awal)].start if awal else 0
    spans: list[SectionSpan] = []
    if awal and all(_cover_like(r) for r in awal):
        spans.append(SectionSpan(0, batas, S.COVER, 0.7))
    else:
        batas = 0
    if batas < ujung:
        spans.append(SectionSpan(batas, ujung, S.UMUM, 0.0))
    return spans


def _sections(text: str, lines: list[LineRecord], bounds: list[Boundary]) -> list[SectionSpan]:
    n = len(text)
    if not bounds:
        return [SectionSpan(0, n, S.UMUM, 0.0)]
    spans = _prefix(lines, bounds[0][0])
    for k, (i, tipe, conf) in enumerate(bounds):
        akhir = lines[bounds[k + 1][0]].start if k + 1 < len(bounds) else n
        spans.append(SectionSpan(lines[i].start, akhir, tipe or S.UMUM, conf))
    return spans


def _detect(doc: StructuredText) -> SectionMap:
    lines = normalize_bold(list(doc.lines))
    body = body_size(lines)
    bounds, judul = plan_bounds(lines, find_headings(lines, body))
    bounds = add_reference_bounds(lines, bounds)
    sections = _sections(doc.text, lines, bounds)
    return SectionMap(sections, build_blocks(lines, sections, judul, body))


def detect_sections(doc: StructuredText) -> SectionMap:
    """Tidak pernah melempar galat: bila gagal, seluruh teks UMUM."""
    try:
        return _detect(doc)
    except Exception as err:  # noqa: BLE001
        logger.warning("Section detection failed: %s", err)
        n = len(getattr(doc, "text", "") or "")
        return SectionMap([SectionSpan(0, n, S.UMUM, 0.0)], [])


def _find(spans: list[SectionSpan], pos: int) -> SectionSpan | None:
    k = bisect.bisect_right([s.start for s in spans], pos) - 1
    return spans[k] if k >= 0 and spans[k].start <= pos < spans[k].end else None


def label_at(smap: SectionMap, char_pos: int) -> tuple[S, float]:
    """Label pada posisi karakter: blok lebih dulu, lalu bagian, selain itu UMUM."""
    for spans in (smap.blocks, smap.sections):
        hit = _find(spans, char_pos)
        if hit is not None:
            return hit.type, hit.confidence
    return S.UMUM, 0.0
