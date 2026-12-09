"""Pengujian unit untuk pembangun konteks parafrase berbasis peta bagian."""
from __future__ import annotations

from app.engine.section_detector import SectionMap, SectionSpan
from app.engine.section_types import SectionType
from app.services.paraphrase_context import build_context
from app.services.section_profiles import profile_for


def test_before_after_stay_inside_same_section() -> None:
    sec1 = "ABSTRAK. Kalimat abstrak penutup yang panjang sekali. "
    s1 = "Kalimat pembuka metode penelitian. "
    target = "Sampel dipilih secara acak dari populasi target."
    s3 = " Pengukuran dilakukan dua kali."
    sec2 = sec1 + s1 + target + s3
    sec3 = " HASIL DAN PEMBAHASAN. Data awal menunjukkan peningkatan."
    full = sec2 + sec3

    m_start = len(sec1)
    m_end = len(sec2)
    t_start = full.index(target)
    t_end = t_start + len(target)

    smap = SectionMap(
        sections=[
            SectionSpan(0, m_start, SectionType.ABSTRAK, 0.9),
            SectionSpan(m_start, m_end, SectionType.METODE, 0.9),
            SectionSpan(m_end, len(full), SectionType.HASIL_PEMBAHASAN, 0.9),
        ],
        blocks=[],
    )

    ctx = build_context(smap, full, t_start, t_end, window=600)
    assert ctx.section == SectionType.METODE
    assert ctx.confident is True
    assert "ABSTRAK" not in ctx.before
    assert "HASIL" not in ctx.after
    assert ctx.before == s1.strip()
    assert ctx.after == s3.strip()
    assert len(ctx.before) <= 600
    assert len(ctx.after) <= 600


def test_position_note_reports_order() -> None:
    sentences = [f"Kalimat ke {i} dalam bagian pendahuluan." for i in range(1, 9)]
    body = " ".join(sentences)
    target = sentences[2]
    start = body.index(target)
    end = start + len(target)

    smap = SectionMap(
        sections=[SectionSpan(0, len(body), SectionType.PENDAHULUAN, 0.85)],
        blocks=[],
    )
    ctx = build_context(smap, body, start, end)
    assert ctx.position_note == "kalimat ke-3 dari 8 pada bagian ini"


def test_low_confidence_falls_back_to_generic() -> None:
    text = "Kalimat pertama pada bagian yang diragukan. Kalimat kedua menyusul."
    target = "Kalimat kedua menyusul."
    start = text.index(target)
    smap = SectionMap(
        sections=[SectionSpan(0, len(text), SectionType.METODE, 0.5)],
        blocks=[],
    )
    ctx = build_context(smap, text, start, len(text))
    assert ctx.section == SectionType.UMUM
    assert ctx.confident is False
    assert ctx.rules == profile_for(SectionType.UMUM).rules


def test_empty_map_gives_generic_context() -> None:
    text = "Paragraf tunggal tanpa struktur bagian terdeteksi."
    smap = SectionMap(sections=[], blocks=[])
    ctx = build_context(smap, text, 0, 16)
    assert ctx.section == SectionType.UMUM
    assert ctx.confident is False
    assert ctx.section_name == profile_for(SectionType.UMUM).name
    assert ctx.position_note == "kalimat ke-1 dari 1 pada bagian ini"


def test_refused_block_preserves_type_and_refuse_message() -> None:
    text = "Tabel 1 Ringkasan Data\nBaris A 10\nBaris B 20"
    row_start = text.index("Baris A 10")
    smap = SectionMap(
        sections=[SectionSpan(0, len(text), SectionType.HASIL_PEMBAHASAN, 0.9)],
        blocks=[SectionSpan(row_start, len(text), SectionType.TABEL_ISI, 0.9)],
    )
    ctx = build_context(smap, text, row_start, row_start + 10)
    assert ctx.section == SectionType.TABEL_ISI
    assert ctx.confident is True
    assert "Isi tabel belum dapat diubah" in ctx.rules


def test_empty_section_text_gives_bagian_awal() -> None:
    smap = SectionMap(sections=[], blocks=[])
    ctx = build_context(smap, "", 0, 0)
    assert ctx.position_note == "bagian awal"
    assert ctx.before == ""
    assert ctx.after == ""
