"""Isi fixture yang meniru naskah nyata, dilabeli tangan dari struktur dokumen (bukan dari pendeteksi).

CHAPTER_ONLY: unggahan satu bab tanpa judul daftar pustaka, penuh kutipan naratif,
keterangan tabel yang langsung diikuti prosa (tabel berupa gambar).
BACK_*: bagian sesudah daftar pustaka (lampiran berjudul, biodata, riwayat hidup).
"""
from app.engine.section_types import SectionType as S

J = S.JUDUL_BAGIAN
_CITES = (
    "Temuan ini sejalan dengan Smith et al. (2020) yang menyatakan bahwa motivasi kerja "
    "berpengaruh positif terhadap kinerja. Penelitian Kurniawan et al. (2018) juga menemukan "
    "hasil yang sama di Jawa Barat, sedangkan Lee et al. (2019) melaporkan pola serupa pada "
    "sektor publik di Korea Selatan. Menurut Rahman, (2019) kinerja dipengaruhi oleh banyak "
    "faktor eksternal seperti beban kerja dan dukungan atasan."
)
_VALID = (
    "Berdasarkan hasil pengujian yang telah dilakukan, seluruh butir pertanyaan pada kuesioner "
    "dinyatakan valid karena nilai r hitung lebih besar dari r tabel pada taraf signifikansi "
    "lima persen."
)
CHAPTER_ONLY: list[tuple] = [
    ("bh", "BAB IV HASIL DAN PEMBAHASAN", J),
    ("bh", "4.1 Hasil Uji Instrumen", J),
    ("p", "Pengujian instrumen dilakukan terhadap tiga puluh responden di luar sampel utama.",
     S.HASIL_PEMBAHASAN),
    ("caption", "Tabel 4.1 Hasil Uji Validitas", S.TABEL_KETERANGAN),
    ("p", _VALID, S.HASIL_PEMBAHASAN),
    ("bh", "4.2 Pembahasan", J),
    ("p", _CITES, S.HASIL_PEMBAHASAN),
    ("p", "Hasil ini konsisten dengan Wijaya, A. (2020) dan Budi dan Sari (2021) yang meneliti "
          "hal serupa pada perguruan tinggi swasta.", S.HASIL_PEMBAHASAN),
    ("p", "Smith et al. (2020) menegaskan pentingnya dukungan atasan.", S.HASIL_PEMBAHASAN),
    ("p", "Kurniawan et al. (2018) menambahkan peran lingkungan kerja.", S.HASIL_PEMBAHASAN),
    ("p", "Lee et al. (2019) menyoroti budaya organisasi di sektor publik.", S.HASIL_PEMBAHASAN),
]

_BIBLIO: list[tuple] = [
    ("bh", "BAB V PENUTUP", J),
    ("p", "Penelitian ini menyimpulkan bahwa motivasi memengaruhi kinerja pegawai.", S.KESIMPULAN),
    ("pb", "", None),
    ("bh", "DAFTAR PUSTAKA", J),
    ("p", "Kurniawan, D., & Putri, S. (2018). Motivasi dan Kinerja. Jurnal Manajemen, 4(1), 1-12.",
     S.DAFTAR_PUSTAKA),
    ("p", "Sugiyono. (2019). Metode Penelitian Kuantitatif. Bandung: Alfabeta.", S.DAFTAR_PUSTAKA),
    ("p", "UNDANG-UNDANG REPUBLIK INDONESIA NOMOR 20 TAHUN 2003", S.DAFTAR_PUSTAKA),
    ("p", "Wijaya, A. (2020). Sistem Layanan Kampus. Jakarta: Penerbit Contoh.", S.DAFTAR_PUSTAKA),
    ("pb", "", None),
]
BACK_APPENDIX: list[tuple] = _BIBLIO + [
    ("bh", "Lampiran 1. Kuesioner Penelitian", J),
    ("p", "Kuesioner ini disusun untuk mengukur kepuasan pengguna layanan akademik.", S.LAMPIRAN),
    ("p", "Petunjuk pengisian: berilah tanda silang pada jawaban yang paling sesuai.", S.LAMPIRAN),
    ("pb", "", None),
    ("bh", "Lampiran 2 Transkrip Wawancara", J),
    ("p", "Wawancara dilakukan dengan kepala bagian layanan pada bulan Maret.", S.LAMPIRAN),
]
_BIO = "Penulis lahir di Bandung pada tahun 2000 dan menempuh pendidikan di kota yang sama."
BACK_BIODATA: list[tuple] = _BIBLIO + [("bh", "Biodata Penulis", J), ("p", _BIO, S.UMUM)]
# Judul huruf kapital tanpa tebal dan tanpa ukuran lebih besar.
BACK_RIWAYAT: list[tuple] = _BIBLIO + [("p", "DAFTAR RIWAYAT HIDUP", J), ("p", _BIO, S.UMUM)]
