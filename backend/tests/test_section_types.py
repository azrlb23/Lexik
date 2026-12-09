"""Tes kosakata judul bagian dokumen."""
import pytest

from app.engine.section_types import REFUSED, SectionType as S, match_heading

POSITIF = {
    S.ABSTRAK: ["ABSTRAK", "Abstract"],
    S.PENDAHULUAN: ["BAB I PENDAHULUAN", "1. Introduction", "I. PENDAHULUAN"],
    S.TINJAUAN_PUSTAKA: ["BAB II TINJAUAN PUSTAKA", "Landasan Teori", "Literature Review"],
    S.METODE: ["BAB III METODE PENELITIAN", "Methods", "Research Methodology"],
    S.HASIL_PEMBAHASAN: ["BAB IV HASIL DAN PEMBAHASAN", "Results and Discussion"],
    S.KESIMPULAN: ["BAB V PENUTUP", "KESIMPULAN DAN SARAN", "Conclusion"],
    S.DAFTAR_PUSTAKA: ["DAFTAR PUSTAKA", "References", "Bibliography"],
    S.GLOSARIUM: ["GLOSARIUM", "Glossary"],
    S.DAFTAR_ISI: ["DAFTAR ISI", "Table of Contents"],
    S.DAFTAR_TABEL: ["DAFTAR TABEL"],
    S.DAFTAR_GAMBAR: ["DAFTAR GAMBAR"],
    S.PENGESAHAN: ["LEMBAR PENGESAHAN"],
    S.KATA_PENGANTAR: ["KATA PENGANTAR", "Acknowledgments"],
    S.LAMPIRAN: ["LAMPIRAN 1", "Appendix A"],
}


@pytest.mark.parametrize(
    ("teks", "tipe"), [(t, s) for s, ts in POSITIF.items() for t in ts]
)
def test_match_heading_indonesian_and_english(teks, tipe):
    assert match_heading(teks) == tipe


@pytest.mark.parametrize(
    "teks",
    [
        "Kesimpulan sementara menunjukkan bahwa hasilnya baik.",
        "Hasil dan pembahasan akan diuraikan pada bab berikutnya karena panjang.",
        "",
        "   ",
        "Pendahuluan " + "x" * 90,
    ],
)
def test_match_heading_rejects_body_sentences(teks):
    assert match_heading(teks) is None


def test_refused_covers_non_paraphrasable():
    wajib = {
        S.COVER, S.PENGESAHAN, S.DAFTAR_ISI, S.DAFTAR_TABEL, S.DAFTAR_GAMBAR,
        S.DAFTAR_LAMPIRAN, S.DAFTAR_PUSTAKA, S.JUDUL_BAGIAN, S.TABEL_ISI,
        S.TABEL_KETERANGAN, S.GAMBAR_KETERANGAN,
    }
    assert wajib <= REFUSED
    assert not {S.ABSTRAK, S.PENDAHULUAN, S.METODE, S.KESIMPULAN, S.UMUM} & REFUSED
