"""Catatan baris terstruktur: offset ke teks akhir plus sinyal format (ukuran, tebal)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import NamedTuple


@dataclass(frozen=True)
class LineRecord:
    start: int
    end: int
    text: str
    size: float | None
    bold: bool | None
    is_table_row: bool
    page: int | None
    blank_before: bool


@dataclass(frozen=True)
class StructuredText:
    text: str
    lines: list[LineRecord]


class LineFeatures(NamedTuple):
    """Sinyal satu baris tak kosong; None berarti tidak diketahui."""

    size: float | None = None
    bold: bool | None = None
    is_table_row: bool = False
    page: int | None = None


def nonblank_lines(text: str) -> list[str]:
    return [ln.strip() for ln in text.split("\n") if ln.strip()]


def attach_features(text: str, features: list[LineFeatures]) -> StructuredText:
    """Pasangkan fitur ke tiap baris tak kosong teks akhir secara berurutan."""
    records: list[LineRecord] = []
    offset = 0
    blank_before = True
    index = 0
    for raw in text.split("\n"):
        stripped = raw.strip()
        if stripped:
            if index >= len(features):
                raise ValueError("Jumlah fitur kurang dari jumlah baris")
            start = offset + (len(raw) - len(raw.lstrip()))
            feat = features[index]
            records.append(LineRecord(
                start, start + len(stripped), stripped, feat.size, feat.bold,
                feat.is_table_row, feat.page, blank_before,
            ))
            index += 1
        blank_before = not stripped
        offset += len(raw) + 1
    if index != len(features):
        raise ValueError("Jumlah fitur melebihi jumlah baris")
    return StructuredText(text, records)


def plain_structured(text: str) -> StructuredText:
    """Teks tanpa informasi format: semua sinyal None."""
    return attach_features(text, [LineFeatures()] * len(nonblank_lines(text)))
