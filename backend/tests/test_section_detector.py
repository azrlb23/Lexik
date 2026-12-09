"""Tes pendeteksi bagian pada fixture DOCX dan PDF."""
from __future__ import annotations

import pytest

from app.engine.file_text_extractor import extract_structured_text
from app.engine.section_detector import SectionMap, SectionSpan, detect_sections, label_at
from app.engine.section_lines import StructuredText
from app.engine.section_types import SectionType as S
from tests.section_fixtures import build_thesis_docx, build_thesis_pdf

_MAIN = {S.ABSTRAK, S.PENGESAHAN, S.KATA_PENGANTAR, S.DAFTAR_ISI, S.DAFTAR_TABEL,
         S.PENDAHULUAN, S.TINJAUAN_PUSTAKA, S.METODE, S.HASIL_PEMBAHASAN, S.KESIMPULAN,
         S.GLOSARIUM, S.DAFTAR_PUSTAKA, S.LAMPIRAN, S.COVER}


@pytest.fixture(scope="module", params=["docx", "pdf"])
def thesis(request, tmp_path_factory):
    path = str(tmp_path_factory.mktemp(request.param) / f"skripsi.{request.param}")
    truth = (build_thesis_docx if request.param == "docx" else build_thesis_pdf)(path)
    doc = extract_structured_text(path)
    return doc, truth, detect_sections(doc)


def _label(thesis, prefix: str) -> S:
    doc, _, smap = thesis
    rec = next(r for r in doc.lines if r.text.startswith(prefix))
    return label_at(smap, rec.start)[0]


def test_first_line_of_every_section_has_true_label(thesis):
    doc, truth, smap = thesis
    seen: set[S] = set()
    for rec in doc.lines:
        benar = truth[rec.text.strip()]
        if benar in _MAIN and benar not in seen:
            seen.add(benar)
            assert label_at(smap, rec.start)[0] == benar, rec.text
    assert seen == _MAIN


def test_headings_are_blocks(thesis):
    for teks in ("BAB I PENDAHULUAN", "DAFTAR PUSTAKA", "ABSTRACT", "LAMPIRAN 1"):
        assert _label(thesis, teks) == S.JUDUL_BAGIAN


def test_toc_lines_stay_in_table_of_contents(thesis):
    assert _label(thesis, "Bab I Pendahuluan ....") == S.DAFTAR_ISI
    assert _label(thesis, "Bab III Metode") == S.DAFTAR_ISI
    assert _label(thesis, "Tabel 2.1 Perbandingan waktu layanan ....") == S.DAFTAR_TABEL


def test_table_rows_and_caption(thesis):
    assert _label(thesis, "Registrasi") == S.TABEL_ISI
    assert _label(thesis, "Layanan") == S.TABEL_ISI
    doc, _, smap = thesis
    cap = next(r for r in doc.lines if r.text == "Tabel 2.1 Perbandingan waktu layanan")
    assert label_at(smap, cap.start)[0] == S.TABEL_KETERANGAN


def test_body_sentence_about_table_follows_parent(thesis):
    assert _label(thesis, "Tabel 2.1 menunjukkan") == S.TINJAUAN_PUSTAKA


def test_numbered_subheading_is_block_and_body_follows_chapter(thesis):
    assert _label(thesis, "1.1 Latar Belakang") == S.JUDUL_BAGIAN
    assert _label(thesis, "Sistem informasi akademik membantu") == S.PENDAHULUAN
    assert _label(thesis, "2.1 Sistem Informasi") == S.JUDUL_BAGIAN
    assert _label(thesis, "5.1 Kesimpulan") == S.JUDUL_BAGIAN
    assert _label(thesis, "Saran bagi peneliti") == S.KESIMPULAN


def test_indonesian_and_english_abstract_detected(thesis):
    assert _label(thesis, "Penelitian ini membahas") == S.ABSTRAK
    assert _label(thesis, "This study examines") == S.ABSTRAK


def test_sections_cover_text_without_overlap(thesis):
    doc, _, smap = thesis
    assert smap.sections[0].start == 0
    assert smap.sections[-1].end == len(doc.text)
    for kiri, kanan in zip(smap.sections, smap.sections[1:]):
        assert kiri.end == kanan.start


def test_confidence_full_for_formatted_headings(thesis):
    assert label_at(thesis[2], next(
        r.start for r in thesis[0].lines if r.text.startswith("Sebagian besar")
    )) == (S.HASIL_PEMBAHASAN, 1.0)


def test_label_at_outside_any_span_is_umum():
    smap = SectionMap(sections=[SectionSpan(0, 5, S.ABSTRAK, 1.0)], blocks=[])
    assert label_at(smap, 99) == (S.UMUM, 0.0)
    assert label_at(smap, 2) == (S.ABSTRAK, 1.0)


def test_detect_sections_never_raises():
    rusak = StructuredText("teks", None)  # type: ignore[arg-type]
    smap = detect_sections(rusak)
    assert label_at(smap, 1)[0] == S.UMUM
