from __future__ import annotations

import os
import sys
from types import SimpleNamespace

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app.services.report_view_helper import attach_sentence_ids


def _sent(sid: str, start: int, end: int, text: str, current: str | None = None):
    return SimpleNamespace(id=sid, start_char=start, end_char=end, sentence_text=text, current_text=current)


def test_attach_sentence_ids_handles_offset_drift_without_collision():
    s1 = "Seluruh diagram arsitektur sistem diverifikasi sesuai standar."
    s2 = "Ruang Lingkup"
    s3 = "Ruang lingkup desain teknis mencakup integrasi layanan inti."
    sentences = [
        _sent("id-30", 100, 162, s1),
        _sent("id-31", 163, 176, s2),
        _sent("id-32", 177, 237, s3),
    ]
    annotations = [
        {"start": 100 + 23, "end": 162 + 23, "text_snippet": s1},
        {"start": 163 + 23, "end": 176 + 23, "text_snippet": s2},
        {"start": 177 + 23, "end": 237 + 23, "text_snippet": s3},
    ]
    attached = attach_sentence_ids(annotations, sentences)
    ids = [item["sentence_id"] for item in attached]
    assert ids == ["id-30", "id-31", "id-32"]
    assert len(set(ids)) == 3


def test_attach_sentence_ids_duplicate_snippet_picks_closest_start():
    dup = "Kesimpulan penelitian menunjukkan peningkatan akurasi."
    sentences = [
        _sent("id-a", 10, 65, dup),
        _sent("id-b", 500, 555, dup),
    ]
    attached = attach_sentence_ids(
        [
            {"start": 515, "end": 570, "text_snippet": dup},
            {"start": 20, "end": 75, "text_snippet": dup},
        ],
        sentences,
    )
    assert attached[0]["sentence_id"] == "id-b"
    assert attached[1]["sentence_id"] == "id-a"


def test_attach_sentence_ids_partial_match_and_empty_snippet_fallback():
    sentences = [
        _sent("id-1", 0, 50, "Pendahuluan metodologi evaluasi otomatis."),
        _sent("id-2", 55, 110, "Pengujian integrasi sistem berbasis vektor."),
    ]
    attached = attach_sentence_ids(
        [
            {"start": 80, "end": 120, "text_snippet": "Pengujian integrasi sistem"},
            {"start": 12, "end": 30, "text_snippet": ""},
        ],
        sentences,
    )
    assert attached[0]["sentence_id"] == "id-2"
    assert attached[1]["sentence_id"] == "id-1"
