"""Pintu mutu akurasi pendeteksi bagian per jenis bagian, per baris."""
from __future__ import annotations

from collections import defaultdict

import pytest

from app.engine.file_text_extractor import extract_structured_text
from app.engine.section_detector import detect_sections, label_at
from app.engine.section_types import REFUSED
from app.engine.section_types import SectionType as S
from tests.section_fixtures import build_english_thesis_docx, build_thesis_docx, build_thesis_pdf
from tests.section_fixtures_hard import (
    build_hard_docx,
    build_hard_pdf,
    build_hard_plain,
    truth_of,
)

from functools import partial

from tests.section_fixture_content_real import (
    BACK_APPENDIX,
    BACK_BIODATA,
    BACK_RIWAYAT,
    CHAPTER_ONLY,
)

MIN_ACCURACY = 0.97
_CASES = {
    "thesis.docx": build_thesis_docx,
    "thesis.pdf": build_thesis_pdf,
    "english.docx": build_english_thesis_docx,
    "hard.docx": build_hard_docx,
    "hard.pdf": build_hard_pdf,
    "hard.txt": build_hard_plain,
    "chapter.docx": partial(build_hard_docx, entries=CHAPTER_ONLY),
    "chapter.pdf": partial(build_hard_pdf, entries=CHAPTER_ONLY, narrow=True),
    "chapter.txt": partial(build_hard_plain, entries=CHAPTER_ONLY),
    "appendix.docx": partial(build_hard_docx, entries=BACK_APPENDIX),
    "appendix.pdf": partial(build_hard_pdf, entries=BACK_APPENDIX),
    "appendix.txt": partial(build_hard_plain, entries=BACK_APPENDIX),
    "biodata.docx": partial(build_hard_docx, entries=BACK_BIODATA),
    "biodata.pdf": partial(build_hard_pdf, entries=BACK_BIODATA),
    "biodata.txt": partial(build_hard_plain, entries=BACK_BIODATA),
    "riwayat.docx": partial(build_hard_docx, entries=BACK_RIWAYAT),
    "riwayat.pdf": partial(build_hard_pdf, entries=BACK_RIWAYAT),
    "riwayat.txt": partial(build_hard_plain, entries=BACK_RIWAYAT),
}


def _score(path: str, truth) -> tuple[dict[S, list[int]], list[str]]:
    doc = extract_structured_text(path)
    smap = detect_sections(doc)
    hitung: dict[S, list[int]] = defaultdict(lambda: [0, 0])
    salah: list[str] = []
    for rec in doc.lines:
        benar = truth_of(rec.text.strip(), truth)
        dapat = label_at(smap, rec.start)[0]
        hitung[benar][1] += 1
        if dapat == benar:
            hitung[benar][0] += 1
        else:
            salah.append(f"{benar.value:>16} -> {dapat.value:<16} {rec.text[:60]}")
        if benar not in REFUSED and dapat in REFUSED:
            salah.append(f"REFUSED PADA ISI: {rec.text[:60]}")
    return hitung, salah


def _table(hitung: dict[S, list[int]]) -> str:
    return "\n".join(
        f"{t.value:<18} {ok}/{n} = {ok / n:.2f}" for t, (ok, n) in sorted(hitung.items())
    )


@pytest.mark.parametrize("name", list(_CASES))
def test_section_accuracy_gate(name, tmp_path):
    path = str(tmp_path / name)
    truth = _CASES[name](path)
    hitung, salah = _score(path, truth)
    laporan = f"{name}\n{_table(hitung)}\n" + "\n".join(salah)
    print(laporan)
    refused_on_body = [s for s in salah if s.startswith("REFUSED")]
    assert not refused_on_body, laporan
    for tipe, (ok, n) in hitung.items():
        assert ok / n >= MIN_ACCURACY, laporan
