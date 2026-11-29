from __future__ import annotations

import re
from typing import Any

from fastapi import HTTPException

from app.services.local_similarity_check import measure_paraphrase_similarity

MIN_LENGTH_RATIO = 0.5
MAX_LENGTH_RATIO = 3.0
MAX_OVERLAP_ORIGINAL = 60.0
MAX_OVERLAP_SOURCE = 50.0
MIN_DISTINCT_RATIO = 0.6
MIN_LETTER_RATIO = 0.7

TOO_SIMILAR_DETAIL = "PARAPHRASE_TOO_SIMILAR: Teks pengganti masih terlalu mirip dengan naskah asli. Silakan pilih variasi lain."
SOURCE_SIMILAR_DETAIL = "PARAPHRASE_TOO_SIMILAR: Teks pengganti masih terlalu mirip dengan sumber yang cocok. Tulis ulang dengan struktur kalimat berbeda."
INVALID_DETAIL = "PARAPHRASE_INVALID: Teks pengganti harus berupa kalimat utuh dengan panjang yang wajar."

_WORD_RE = re.compile(r"[^\W\d_]{2,}")


def _words(text: str) -> list[str]:
    return _WORD_RE.findall((text or "").lower())


def source_texts_for_sentence(annotations: Any, sentence_id: Any, start_char: int) -> list[str]:
    """Mengumpulkan teks sumber yang dicocokkan pada kalimat dari anotasi laporan."""
    texts: list[str] = []
    for raw in annotations or []:
        if not isinstance(raw, dict):
            continue
        sid = raw.get("sentence_id")
        same = (str(sid) == str(sentence_id)) if sid else int(raw.get("start", -1)) == start_char
        if not same:
            continue
        texts.extend(str(x.get("matched_source_text")) for x in raw.get("secondary_sources") or [] if isinstance(x, dict) and x.get("matched_source_text"))
    return texts


def check_standalone_shape(new_text: str) -> None:
    """Pemeriksaan murah tanpa teks asli: cukup kata, tidak berulang, bukan simbol atau angka saja."""
    words = _words(new_text)
    stripped = re.sub(r"\s+", "", new_text or "")
    letters = sum(ch.isalpha() for ch in stripped)
    repetitive = words and len(set(words)) < MIN_DISTINCT_RATIO * len(words)
    noisy = not stripped or letters / len(stripped) < MIN_LETTER_RATIO
    if len(words) < 3 or repetitive or noisy:
        raise HTTPException(status_code=400, detail=INVALID_DETAIL)


def _check_shape(old_text: str, new_text: str) -> None:
    check_standalone_shape(new_text)
    new_count, old_count = len(_words(new_text)), len(_words(old_text))
    if new_count < int(old_count * MIN_LENGTH_RATIO) or new_count > max(30, int(old_count * MAX_LENGTH_RATIO)):
        raise HTTPException(status_code=400, detail=INVALID_DETAIL)


def validate_replacement(old_text: str, new_text: str, source_texts: list[str], match_type: str | None) -> None:
    """Menolak teks pengganti yang asal-asalan, sama dengan aslinya, atau masih menyalin sumber."""
    if (new_text or "").strip().lower() == (old_text or "").strip().lower():
        raise HTTPException(status_code=400, detail=TOO_SIMILAR_DETAIL)
    _check_shape(old_text, new_text)
    if match_type in ("RED", "ORANGE"):
        sim = measure_paraphrase_similarity(old_text, new_text)
        if max(sim["lexical_overlap_pct"], sim["word_overlap_pct"]) >= MAX_OVERLAP_ORIGINAL:
            raise HTTPException(status_code=400, detail=TOO_SIMILAR_DETAIL)
    for src in source_texts:
        sim = measure_paraphrase_similarity(src, new_text)
        if max(sim["lexical_overlap_pct"], sim["word_overlap_pct"]) >= MAX_OVERLAP_SOURCE:
            raise HTTPException(status_code=400, detail=SOURCE_SIMILAR_DETAIL)
