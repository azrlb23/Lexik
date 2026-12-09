"""Tipe bagian dokumen dan kosakata judul (Indonesia dan Inggris)."""
import re
from enum import Enum

MAX_HEADING_CHARS = 90


class SectionType(str, Enum):
    COVER = "COVER"
    PENGESAHAN = "PENGESAHAN"
    ABSTRAK = "ABSTRAK"
    KATA_PENGANTAR = "KATA_PENGANTAR"
    DAFTAR_ISI = "DAFTAR_ISI"
    DAFTAR_TABEL = "DAFTAR_TABEL"
    DAFTAR_GAMBAR = "DAFTAR_GAMBAR"
    DAFTAR_LAMPIRAN = "DAFTAR_LAMPIRAN"
    GLOSARIUM = "GLOSARIUM"
    PENDAHULUAN = "PENDAHULUAN"
    TINJAUAN_PUSTAKA = "TINJAUAN_PUSTAKA"
    METODE = "METODE"
    HASIL_PEMBAHASAN = "HASIL_PEMBAHASAN"
    KESIMPULAN = "KESIMPULAN"
    DAFTAR_PUSTAKA = "DAFTAR_PUSTAKA"
    LAMPIRAN = "LAMPIRAN"
    JUDUL_BAGIAN = "JUDUL_BAGIAN"
    TABEL_ISI = "TABEL_ISI"
    TABEL_KETERANGAN = "TABEL_KETERANGAN"
    GAMBAR_KETERANGAN = "GAMBAR_KETERANGAN"
    UMUM = "UMUM"


_RAW_PATTERNS: dict[SectionType, str] = {
    SectionType.ABSTRAK: r"abstrak|abstract|intisari|ringkasan( eksekutif)?|executive summary",
    SectionType.KATA_PENGANTAR: (
        r"kata pengantar|prakata|preface|foreword|acknowledge?ments?|ucapan terima kasih"
    ),
    SectionType.DAFTAR_ISI: r"daftar isi|table of contents|contents",
    SectionType.DAFTAR_TABEL: r"daftar tabel|list of tables",
    SectionType.DAFTAR_GAMBAR: r"daftar gambar|list of figures",
    SectionType.DAFTAR_LAMPIRAN: r"daftar lampiran|list of appendices",
    SectionType.GLOSARIUM: r"glosarium|glossary|daftar istilah",
    SectionType.PENDAHULUAN: r"pendahuluan|introduction|latar belakang",
    SectionType.TINJAUAN_PUSTAKA: (
        r"(tinjauan|kajian) pustaka|landasan teori|(tinjauan|kajian) teori"
        r"|literature review|related work|theoretical (framework|background)"
    ),
    SectionType.METODE: (
        r"(metode|metodologi)( penelitian)?|methods?|methodology"
        r"|research (methods?|methodology)|materials? and methods?|bahan dan metode"
    ),
    SectionType.HASIL_PEMBAHASAN: (
        r"hasil( penelitian)?( dan pembahasan)?|pembahasan|results?( and discussion)?"
        r"|discussion|findings"
    ),
    SectionType.KESIMPULAN: (
        r"penutup|(kesimpulan|simpulan)( dan (saran|rekomendasi))?|saran"
        r"|conclusions?( and (recommendations|future work))?"
    ),
    SectionType.DAFTAR_PUSTAKA: r"daftar (pustaka|referensi)|referensi|references|bibliography",
    SectionType.PENGESAHAN: (
        r"(halaman |lembar )?(pengesahan|persetujuan)|lembar pernyataan( keaslian)?"
        r"|approval( sheet| page)?"
    ),
    SectionType.LAMPIRAN: (
        r"(lampiran|appendix)( [a-z0-9]{1,3}[.:)]?( \S+){0,8})?|appendices"
    ),
}

HEADING_PATTERNS: dict[SectionType, re.Pattern[str]] = {
    tipe: re.compile(pola) for tipe, pola in _RAW_PATTERNS.items()
}

# Bagian yang tidak boleh diparafrase.
REFUSED: frozenset[SectionType] = frozenset({
    SectionType.COVER, SectionType.PENGESAHAN, SectionType.DAFTAR_ISI,
    SectionType.DAFTAR_TABEL, SectionType.DAFTAR_GAMBAR, SectionType.DAFTAR_LAMPIRAN,
    SectionType.DAFTAR_PUSTAKA, SectionType.JUDUL_BAGIAN, SectionType.TABEL_ISI,
    SectionType.TABEL_KETERANGAN, SectionType.GAMBAR_KETERANGAN,
})

_NUMBERING = re.compile(
    r"^(?:(?:bab|chapter)\s+(?:[ivxlc]+|\d+)\b|\d+(?:\.\d+)*[.)]?(?=\s)|[ivxlc]+[.)](?=\s)"
    r"|[a-z][.)](?=\s))[\s.:\-]*"
)


# "Lampiran 1 berisi ..." adalah kalimat, bukan judul lampiran berjudul.
_APPENDIX_SENTENCE = re.compile(r"^(?i:lampiran|appendix)\s+\S+\s+[a-z]")


def match_heading(line_text: str) -> SectionType | None:
    """Kembalikan tipe bagian bila seluruh baris adalah judul yang dikenal."""
    teks = " ".join(line_text.split())
    if not teks or len(teks) > MAX_HEADING_CHARS:
        return None
    bersih = _NUMBERING.sub("", teks.lower()).strip(" .:")
    for tipe, pola in HEADING_PATTERNS.items():
        if pola.fullmatch(bersih):
            if tipe == SectionType.LAMPIRAN and _APPENDIX_SENTENCE.match(teks):
                return None
            return tipe
    return None
