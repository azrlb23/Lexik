"""Pembangun konteks bagian dan kalimat sekitar untuk prompt parafrase."""
from __future__ import annotations

from dataclasses import dataclass

from app.engine.preprocessor import SentenceSpan, TextPreprocessor
from app.engine.section_detector import SectionMap, SectionSpan, label_at
from app.engine.section_types import REFUSED, SectionType
from app.services.section_profiles import profile_for


@dataclass(frozen=True)
class ParaphraseContext:
    """Konteks lokal dan aturan bagian untuk satu target parafrase."""

    section: SectionType
    section_name: str
    position_note: str
    before: str
    after: str
    rules: str
    confident: bool


def _enclosing_bounds(smap: SectionMap, pos: int, text_len: int) -> tuple[int, int]:
    for span in smap.sections:
        if span.start <= pos < span.end:
            return span.start, span.end
    return 0, text_len


def _locate_sentence_index(
    sentences: list[SentenceSpan],
    rel_start: int,
    rel_end: int,
) -> int:
    for span in sentences:
        if span.start_char <= rel_start < span.end_char:
            return span.index + 1
    for span in sentences:
        if span.start_char < rel_end and span.end_char > rel_start:
            return span.index + 1
    closest = min(
        sentences,
        key=lambda s: min(abs(rel_start - s.start_char), abs(rel_start - s.end_char)),
    )
    return closest.index + 1


def _build_position_note(section_text: str, rel_start: int, rel_end: int) -> str:
    sentences = TextPreprocessor.segment_sentences(section_text)
    if not sentences:
        return "bagian awal"
    idx = _locate_sentence_index(sentences, rel_start, rel_end)
    return f"kalimat ke-{idx} dari {len(sentences)} pada bagian ini"


def build_context(
    smap: SectionMap,
    text: str,
    start_char: int,
    end_char: int,
    window: int = 600,
) -> ParaphraseContext:
    """Bangun konteks lokal yang tetap berada di dalam batas bagian yang sama."""
    pos = max(0, start_char)
    end_pos = max(pos, min(len(text), end_char))
    sec_type, conf = label_at(smap, pos)

    if sec_type not in REFUSED and conf < 0.7:
        effective_type = SectionType.UMUM
        confident = False
    else:
        effective_type = sec_type
        confident = conf >= 0.7

    span_start, span_end = _enclosing_bounds(smap, pos, len(text))
    win = max(0, window)
    before = text[max(span_start, pos - win) : pos].strip()
    after = text[end_pos : min(span_end, end_pos + win)].strip()

    section_slice = text[span_start:span_end]
    position_note = _build_position_note(
        section_slice,
        max(0, pos - span_start),
        max(0, end_pos - span_start),
    )

    prof = profile_for(effective_type)
    return ParaphraseContext(
        section=effective_type,
        section_name=prof.name,
        position_note=position_note,
        before=before,
        after=after,
        rules=prof.rules or prof.refuse_message or "",
        confident=confident,
    )


__all__ = ["ParaphraseContext", "SectionSpan", "build_context"]
