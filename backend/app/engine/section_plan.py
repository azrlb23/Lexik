"""Perencanaan batas bagian: judul mana membuka bagian, mana hanya blok judul."""
from __future__ import annotations

from collections import Counter

from app.engine.section_layout import MAIN_TYPES, TOC_TYPES, Heading
from app.engine.section_lines import LineRecord
from app.engine.section_signals import (
    is_all_caps,
    is_sentence,
    is_toc_entry,
    looks_like_reference,
    word_count,
)
from app.engine.section_types import SectionType as S

_FRONT = frozenset({S.PENGESAHAN, S.ABSTRAK, S.KATA_PENGANTAR}) | TOC_TYPES
_BACK = frozenset({S.GLOSARIUM, S.DAFTAR_PUSTAKA, S.LAMPIRAN})
_MIN_REF_RUN = 3  # rujukan berurutan minimal tanpa judul
_MAX_REF_GAP = 2  # baris lanjutan (rujukan terbungkus) di antara dua rujukan
_END = (".", "?", "!", ",", ";", ":")
Boundary = tuple[int, S | None, float]  # indeks baris awal, tipe (None = UMUM), keyakinan


def _opens(h: Heading, cur: S | None, has_bab: bool, seen_bab: bool) -> bool:
    """Apakah judul ini membuka bagian baru atau hanya menjadi blok judul."""
    if h.kind == "chapter":
        return True
    if h.kind != "top" or h.type == cur:
        return False
    if cur == S.DAFTAR_PUSTAKA and h.type not in _BACK:
        return False
    if has_bab and (h.type in MAIN_TYPES or (h.type in _FRONT and seen_bab)):
        return False  # pada skripsi ber-BAB, bab utama hanya dibuka judul BAB
    return True


def _ends_toc(lines: list[LineRecord], i: int) -> bool:
    """Baris isi menutup daftar isi; entri daftar isi yang terbungkus tidak."""
    teks = lines[i].text
    if is_toc_entry(teks):
        return False
    lanjut = lines[i + 1].text if i + 1 < len(lines) else ""
    return is_sentence(teks) or (word_count(teks) >= 8 and not is_toc_entry(lanjut))


def _closes_refs(lines: list[LineRecord], i: int, h: Heading | None) -> bool:
    """Judul lain di dalam daftar pustaka menutupnya, kecuali judul kelompok rujukan."""
    teks = lines[i].text
    if h is not None:
        lain = h.kind == "generic" or (h.kind == "top" and h.type not in _BACK)
    else:  # judul tanpa format, mis. DAFTAR RIWAYAT HIDUP atau baris tunggal teks polos
        rec = lines[i]
        polos = rec.size is None and rec.bold is None and rec.blank_before and teks[0].isupper()
        lain = (is_all_caps(teks) or polos) and word_count(teks) <= 6 and not teks.endswith(_END)
        lain = lain and not any(c.isdigit() for c in teks) and not is_toc_entry(teks)
    lanjut = lines[i + 1].text if i + 1 < len(lines) else ""
    return lain and not looks_like_reference(lanjut)


def plan_bounds(lines: list[LineRecord], heads: list[Heading]) -> tuple[list[Boundary], list[tuple]]:
    """Mesin keadaan: batas bagian dan blok judul (indeks baris, keyakinan)."""
    has_bab = any(h.kind == "chapter" for h in heads)
    by_index = {h.index: h for h in heads}
    sisa = Counter(h.key for h in heads)
    bounds: list[Boundary] = []
    judul: list[tuple] = []
    cur, isi, seen_bab = None, False, False
    for i, rec in enumerate(lines):
        h = by_index.get(i)
        if h is not None:
            sisa[h.key] -= 1
        if cur == S.DAFTAR_PUSTAKA and _closes_refs(lines, i, h):
            judul.append((i, h.confidence if h else 0.7))  # mis. riwayat hidup menutup pustaka
            bounds.append((i, None, 0.0))
            cur = None
            continue
        if h is None:
            if cur in TOC_TYPES and _ends_toc(lines, i):
                bounds.append((i, None, 0.0))
                cur, isi = None, False
            continue
        if cur in TOC_TYPES and sisa[h.key] > 0:
            continue  # entri daftar isi yang mengulang judul sesudahnya
        if h.kind == "generic" and not isi:
            continue
        judul += [(j, h.confidence) for j in (h.index, *h.extra)]
        if _opens(h, cur, has_bab, seen_bab):
            bounds.append((i, h.type, h.confidence if h.type else 0.0))
            cur = h.type
            isi = h.kind == "chapter" or h.type in MAIN_TYPES
            seen_bab = seen_bab or h.kind == "chapter"
    return bounds, judul


def add_reference_bounds(lines: list[LineRecord], bounds: list[Boundary]) -> list[Boundary]:
    """Penguat: deretan rujukan di ujung bagian terakhir tanpa judul DAFTAR PUSTAKA."""
    if any(t == S.DAFTAR_PUSTAKA for _, t, _ in bounds):
        return bounds
    k = len(bounds) - (1 if bounds and bounds[-1][1] == S.LAMPIRAN else 0)
    awal = bounds[k - 1][0] + 1 if k > 0 else 0
    akhir = bounds[k][0] if k < len(bounds) else len(lines)
    rujukan = [i for i in range(awal, akhir) if looks_like_reference(lines[i].text)]
    if not rujukan or akhir - rujukan[-1] > _MAX_REF_GAP + 1:
        return bounds  # deretan harus sampai ujung bagian
    r0 = len(rujukan) - 1
    while r0 > 0 and rujukan[r0] - rujukan[r0 - 1] <= _MAX_REF_GAP + 1:
        r0 -= 1  # mundur selama rujukan berurutan (paling banyak 2 baris lanjutan)
    if len(rujukan) - r0 < _MIN_REF_RUN:
        return bounds
    return sorted([*bounds, (rujukan[r0], S.DAFTAR_PUSTAKA, 0.7)])
