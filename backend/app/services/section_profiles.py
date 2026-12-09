"""Profil aturan dan pesan penolakan per bagian dokumen akademik."""
from __future__ import annotations

from dataclasses import dataclass

from app.engine.section_types import REFUSED, SectionType


@dataclass(frozen=True)
class SectionProfile:
    """Aturan parafrase atau pesan penolakan untuk satu tipe bagian dokumen."""

    name: str
    rules: str
    refuse_message: str | None = None


def _refuse(name: str, message: str) -> SectionProfile:
    return SectionProfile(name=name, rules="", refuse_message=message)


def _allow(name: str, rules: str) -> SectionProfile:
    return SectionProfile(name=name, rules=rules, refuse_message=None)


PROFILES: dict[SectionType, SectionProfile] = {
    SectionType.COVER: _refuse(
        "Halaman Sampul",
        "Halaman sampul berisi identitas resmi naskah sehingga tidak dapat diparafrase.",
    ),
    SectionType.PENGESAHAN: _refuse(
        "Halaman Pengesahan",
        "Halaman pengesahan dan pernyataan keaslian merupakan dokumen legal yang harus tetap utuh.",
    ),
    SectionType.DAFTAR_ISI: _refuse(
        "Daftar Isi",
        "Daftar isi memuat struktur bab dan nomor halaman yang tidak boleh diparafrase.",
    ),
    SectionType.DAFTAR_TABEL: _refuse(
        "Daftar Tabel",
        "Daftar tabel merupakan indeks judul tabel dan nomor halaman yang harus tetap baku.",
    ),
    SectionType.DAFTAR_GAMBAR: _refuse(
        "Daftar Gambar",
        "Daftar gambar merupakan indeks judul gambar dan nomor halaman yang harus tetap baku.",
    ),
    SectionType.DAFTAR_LAMPIRAN: _refuse(
        "Daftar Lampiran",
        "Daftar lampiran merupakan indeks berkas pendukung yang tidak dapat diparafrase.",
    ),
    SectionType.DAFTAR_PUSTAKA: _refuse(
        "Daftar Pustaka",
        "Entri daftar pustaka mengikuti format sitasi baku sehingga tidak boleh diubah.",
    ),
    SectionType.JUDUL_BAGIAN: _refuse(
        "Judul Bagian",
        "Judul bab atau subbab adalah penanda struktur dokumen yang tidak perlu diparafrase.",
    ),
    SectionType.TABEL_ISI: _refuse(
        "Isi Tabel",
        "Isi tabel belum dapat diubah oleh sistem parafrase karena memuat data terstruktur.",
    ),
    SectionType.TABEL_KETERANGAN: _refuse(
        "Keterangan Tabel",
        "Judul dan catatan tabel terikat langsung dengan angka tabel sehingga tidak diparafrase.",
    ),
    SectionType.GAMBAR_KETERANGAN: _refuse(
        "Keterangan Gambar",
        "Judul dan sumber gambar merujuk langsung pada ilustrasi sehingga tidak diparafrase.",
    ),
    SectionType.ABSTRAK: _allow(
        "Abstrak",
        "Ringkas dan padat dalam ragam baku tanpa menambah fakta baru, "
        "serta pertahankan urutan tujuan, metode, hasil, dan simpulan.",
    ),
    SectionType.KATA_PENGANTAR: _allow(
        "Kata Pengantar",
        "Gunakan bahasa formal yang santun, pertahankan nama pihak yang disebut, "
        "dan jaga alur ucapan terima kasih.",
    ),
    SectionType.PENDAHULUAN: _allow(
        "Pendahuluan",
        "Pertahankan konteks masalah, rumusan tujuan, dan sitasi sumber "
        "dengan alur argumentasi deduktif yang jelas.",
    ),
    SectionType.TINJAUAN_PUSTAKA: _allow(
        "Tinjauan Pustaka",
        "Jaga ketepatan istilah teoretis, pertahankan atribusi penulis dan tahun, "
        "serta hindari perubahan makna temuan terdahulu.",
    ),
    SectionType.METODE: _allow(
        "Metode Penelitian",
        "Pertahankan ketepatan prosedur, ukuran sampel, variabel, alat, dan angka "
        "tanpa mengubah urutan langkah penelitian.",
    ),
    SectionType.HASIL_PEMBAHASAN: _allow(
        "Hasil dan Pembahasan",
        "Jaga keakuratan nilai numerik, satuan, dan perbandingan data "
        "serta bedakan antara temuan empiris dan interpretasi.",
    ),
    SectionType.KESIMPULAN: _allow(
        "Kesimpulan dan Saran",
        "Sajikan simpulan yang konsisten dengan hasil penelitian tanpa klaim baru "
        "dan rumuskan saran secara spesifik.",
    ),
    SectionType.GLOSARIUM: _allow(
        "Glosarium",
        "Pertahankan istilah pokok yang didefinisikan dan ubah redaksi penjelasan "
        "secara presisi tanpa mengaburkan arti teknis.",
    ),
    SectionType.LAMPIRAN: _allow(
        "Lampiran",
        "Pertahankan kode, label, dan data mentah rujukan sambil merapikan "
        "kalimat pengantar atau keterangan naratif.",
    ),
    SectionType.UMUM: _allow(
        "Bagian Umum",
        "Gunakan bahasa akademik baku yang jelas, jaga makna asli, "
        "dan pertahankan seluruh fakta, angka, serta sitasi.",
    ),
}


def profile_for(t: SectionType) -> SectionProfile:
    """Kembalikan profil untuk tipe bagian dokumen, fallback ke UMUM."""
    return PROFILES.get(t, PROFILES[SectionType.UMUM])


__all__ = ["PROFILES", "REFUSED", "SectionProfile", "profile_for"]
