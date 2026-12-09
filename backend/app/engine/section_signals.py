"""Sinyal per baris untuk pendeteksi bagian: entri daftar isi, keterangan, rujukan, bukti judul."""
from __future__ import annotations

import re

from app.engine.section_lines import LineRecord

_LEADER_PAGE = re.compile(r"(?:\.{3,}|…+|(?:\. ){3,}|_{3,})\s*(?:[ivxlcdm]+|\d{1,3})$", re.I)
_TRAIL_PAGE = re.compile(r"^(.*\S)\s+([ivxlcdm]+|\d{1,3})$", re.I)
# Kata yang angka sesudahnya adalah nomor label, bukan nomor halaman.
_LABEL_WORDS = {
    "bab", "chapter", "lampiran", "appendix", "tabel", "table", "gambar", "figure", "fig",
    "halaman", "page", "nim", "no", "nomor", "tahun", "pasal", "ayat", "part", "bagian",
}
_SENTENCE_BREAK = re.compile(r"[.?!]\s")
_TABLE_CAP = re.compile(r"^(?:tabel|table)\s+(?:\d+(?:[.\-]\d+)*|[ivxlc]+)\b\s*[.:\-]?\s*(.*)$", re.I)
_FIGURE_CAP = re.compile(
    r"^(?:gambar|figure|fig\.)\s+(?:\d+(?:[.\-]\d+)*|[ivxlc]+)\b\s*[.:\-]?\s*(.*)$", re.I
)
_CAPTION_VERB = re.compile(
    r"\b(?:bahwa|that|menunjukkan|memperlihatkan|menyajikan|shows?|showed|presents?"
    r"|indicates?|illustrates?|depicts?)\b", re.I,
)
_NAME = r"[A-Z][\w'’\-]+(?: [A-Z][\w'’\-]+)*"
_PERSON = rf"{_NAME},\s+(?:[A-Z]\.\s*-?\s*)+"
_AUTHORS = rf"{_PERSON}(?:,?\s*(?:&|dan|and)?\s*{_PERSON})*(?:,?\s*et al\.)?"
_ORG = r"[A-Z][\w&'’\-]*,?(?: (?:[A-Z][\w&'’\-]*,?|dan|and|of|&))*\."
# Tahun harus langsung mengikuti blok penulis lalu diikuti judul, bukan kalimat.
_ENTRY = re.compile(
    rf"^(?:{_AUTHORS}|{_ORG})\s*\(?(?:19|20)\d{{2}}[a-z]?\)?[.,]\s+\S+\s+\S+"
)
_IEEE = re.compile(r"^\[\d{1,3}\]\s+\S")
_YEAR = re.compile(r"\b(?:19|20)\d{2}\b")


def word_count(text: str) -> int:
    return len(text.split())


def is_sentence(text: str) -> bool:
    """Baris berbentuk kalimat isi: berakhir tanda baca akhir dan cukup panjang."""
    n = word_count(text)
    return n > 20 or (text.rstrip().endswith((".", "?", "!")) and n >= 5)


def is_toc_entry(text: str) -> bool:
    """Entri daftar isi: titik penuntun atau nomor halaman di ujung baris."""
    teks = " ".join(text.split())
    if _LEADER_PAGE.search(teks):
        return True
    m = _TRAIL_PAGE.match(teks)
    if not m:
        return False
    depan = m.group(1)
    kata = depan.split()
    if kata[-1].lower().strip(".:") in _LABEL_WORDS or len(kata) > 15:
        return False
    if _SENTENCE_BREAK.search(depan) or depan.endswith((".", ",", ";", ":")):
        return False
    return depan[0].isupper() or depan[0].isdigit()


def _caption(pattern: re.Pattern[str], text: str) -> bool:
    teks = " ".join(text.split())
    m = pattern.match(teks)
    if not m or "|" in teks:
        return False
    sisa = m.group(1)
    if not sisa:
        return True
    kata = sisa.split()
    if len(kata) > 20 or not (kata[0][0].isupper() or kata[0][0].isdigit()):
        return False
    if _CAPTION_VERB.search(sisa):
        return False
    return not (sisa.endswith(".") and len(kata) > 10)


def is_table_caption(text: str) -> bool:
    return _caption(_TABLE_CAP, text)


def is_figure_caption(text: str) -> bool:
    return _caption(_FIGURE_CAP, text)


def looks_like_reference(text: str) -> bool:
    """Entri daftar pustaka gaya APA/Harvard, nama lembaga, atau IEEE."""
    teks = " ".join(text.split())
    if word_count(teks) < 4 or not _YEAR.search(teks):
        return False
    return bool(_ENTRY.match(teks) or _IEEE.match(teks))


def is_all_caps(text: str) -> bool:
    huruf = [c for c in text if c.isalpha()]
    return len(huruf) >= 2 and all(c.isupper() for c in huruf)


def size_ratio(rec: LineRecord, body_size: float | None) -> float | None:
    if rec.size is None or not body_size:
        return None
    return rec.size / body_size


def has_format_evidence(rec: LineRecord, body_size: float | None) -> bool:
    """Bukti huruf nyata: lebih besar dari isi atau tebal."""
    rasio = size_ratio(rec, body_size)
    return bool(rec.bold) or (rasio is not None and rasio >= 1.05)


def heading_evidence(rec: LineRecord, body_size: float | None) -> float:
    """Skor 0..1 bahwa baris tampil sebagai judul; baris tabel selalu 0."""
    if rec.is_table_row:
        return 0.0
    caps = 0.3 if is_all_caps(rec.text) else 0.0
    if rec.size is None and rec.bold is None:  # teks polos: cukup berdiri sendiri
        return min(1.0, (0.5 if rec.blank_before else 0.0) + caps)
    skor = caps + (0.5 if rec.bold else 0.0) + (0.1 if rec.blank_before else 0.0)
    rasio = size_ratio(rec, body_size)
    if rasio is not None:
        skor += 0.5 if rasio >= 1.15 else 0.3 if rasio >= 1.05 else 0.0
    return min(1.0, skor)
