# LAPORAN PROYEK AKHIR
## Mata Kuliah Interaksi Manusia dan Komputer (IF201427)

**Perancangan dan Evaluasi Heuristik Antarmuka Sistem Interaktif Berpusat pada Pengguna (User-Centered Design) pada Sistem VeriText AI**

Disusun oleh: [Diisi nama anggota dan NIM]
Dosen pengampu: [Diisi]
Tanggal: [Diisi]

---

**Catatan spesifikasi cetak (untuk konversi ke Word/PDF).** Font Times New Roman 12 pt (judul bab 14 pt tebal, subbab 12 pt tebal), spasi 1,15, perataan teks rata kiri-kanan (justify), margin 2,54 cm pada keempat sisi. Seluruh isi dicetak hitam-putih (monokrom), tanpa emoji dan tanpa tanda pisah panjang. Batas isi maksimal 15 halaman, tidak termasuk sampul, daftar isi, daftar pustaka, dan lampiran.

**Catatan integritas data.** Bagian yang membutuhkan data responden atau hasil evaluator tambahan sengaja dibiarkan kosong dan ditandai `[Diisi setelah pengumpulan data nyata]`. Tidak ada data yang dikarang. Seluruh temuan Evaluator Utama berasal dari pembacaan kode antarmuka (tanpa menjalankan aplikasi di peramban), sehingga perlu diverifikasi ulang pada pengujian langsung.

---

## DAFTAR ISI

1. Pendahuluan
2. Landasan Prinsip IMK
3. Riset Pengguna dan Analisis Kompetitor
4. Dokumen UX: Persona dan User Journey
5. Perancangan Prototipe
6. Evaluasi Heuristik Putaran 1
7. Audit Aksesibilitas Dasar dan Etika
8. Rencana Tindak Lanjut dan Penutup

Daftar Pustaka

---

## BAB 1. PENDAHULUAN

### 1.1 Latar Belakang

Mahasiswa tingkat akhir dan peneliti wajib memastikan naskah bebas plagiarisme sebelum diserahkan. Alat yang tersedia umumnya terkunci pada institusi sehingga sulit diakses secara mandiri, atau berlangganan dengan mata uang asing. Hasilnya sering hanya berupa satu persentase tanpa penjelasan: pengguna tidak tahu kalimat mana yang bermasalah, mengapa, dan bagaimana memperbaikinya. Selain itu, pengguna cemas apakah naskah mereka disimpan atau dipakai ulang tanpa izin.

VeriText AI adalah layanan swalayan (self-service) pemeriksa orisinalitas naskah akademik berbahasa Indonesia. Sistem memakai tiga peran: `FREE`, `PREMIUM`, dan `ADMIN` (admin hanya memantau). Setiap pengguna baru memperoleh 5 token gratis dan 3 kali kuota percobaan AI setelah email diverifikasi dengan kode 6 digit. Biaya audit adalah min(5, ceil(jumlah kata / 2.500)) token. Skor komposit dihitung dari 0,50 leksikal, 0,35 semantik, dan 0,15 stilometri, dengan tiga langkah deteksi: Winnowing, semantik (MiniLM dan re-ranker IndoBERT), serta stilometri dengan penilai LLM. Kalimat ditandai dengan kategori Merah (leksikal), Oranye (semantik), Kuning (anomali stilometri atau pola AI), dan Hijau (sudah diperbaiki).

Karena sistem ini sarat konsep teknis (skor berbobot, tiga kategori temuan, token, parafrase), antarmukanya menuntut perancangan berpusat pada pengguna agar beban kognitif tetap rendah.

### 1.2 Problem Statement

Bagaimana pengguna akademik dapat memeriksa orisinalitas naskah secara mandiri, memahami asal skor kemiripan, memperbaiki kalimat bermasalah, dan tetap yakin bahwa naskah mereka tidak disimpan tanpa izin?

### 1.3 Tujuan

1. Merancang antarmuka VeriText AI dengan pendekatan User-Centered Design (UCD), mencakup riset pengguna, persona, journey map, dan prototipe.
2. Mengevaluasi antarmuka yang ada dengan 10 heuristik Nielsen (Putaran 1) beserta tingkat keparahan (severity) 0-4.
3. Mengaudit aksesibilitas dasar (WCAG) dan aspek etika data (UU PDP No. 27/2022).
4. Menyusun prioritas perbaikan menuju Evaluasi Putaran 2.

### 1.4 Target Pengguna

| Segmen | Peran sistem | Karakter utama |
|---|---|---|
| Mahasiswa tingkat akhir | `FREE` | Naskah per bab (kurang dari 2.500 kata), sensitif biaya, tenggat mepet |
| Peneliti, kandidat doktor, mahasiswa pascasarjana | `PREMIUM` | Naskah panjang (hingga 15 MB), butuh bukti sah dan perbaikan bermutu |
| Pengelola sistem | `ADMIN` | Hanya memantau (baca-saja), di luar fokus evaluasi pengguna akhir |

### 1.5 Kebutuhan Fungsional dan Non-Fungsional

| Kode | Kebutuhan Fungsional |
|---|---|
| KF-1 | Registrasi, verifikasi email 6 digit, dan masuk (termasuk Google) |
| KF-2 | Unggah naskah (FREE maksimal 2.500 kata dan 15 MB), estimasi biaya token sebelum pemotongan |
| KF-3 | Audit tiga langkah dengan status progres dan laporan skor komposit per kalimat |
| KF-4 | Sorotan kalimat berkategori Merah, Oranye, Kuning, Hijau beserta sumber dan rincian |
| KF-5 | Parafrase tiga mode (kalimat, paragraf, halaman) dan asisten AI (PREMIUM; FREE mendapat percobaan terbatas) |
| KF-6 | Pembelian token via Midtrans (satuan Rp 2.000, atau paket Rp 25.000 sampai Rp 150.000) |
| KF-7 | Unduh PDF resmi ber-QR dan verifikasi publik `/verify/{uuid}` (PREMIUM) |
| KF-8 | Riwayat audit dan penghapusan permanen naskah beserta data turunannya |

| Kode | Kebutuhan Non-Fungsional |
|---|---|
| KN-1 | Kegunaan: alur Periksa, Laporan, Perbaiki dapat diselesaikan tanpa pelatihan |
| KN-2 | Aksesibilitas: mengacu WCAG 2.1 AA (kontras, fokus, keyboard, ARIA) |
| KN-3 | Privasi: naskah tidak masuk korpus otomatis, hapus permanen sesuai UU PDP No. 27/2022 |
| KN-4 | Keamanan: transaksi saldo atomik, verifikasi webhook pembayaran SHA-512 |
| KN-5 | Responsivitas: dapat dipakai di laptop dan ponsel |
| KN-6 | Bahasa: antarmuka berbahasa Indonesia dengan istilah yang konsisten |

---

## BAB 2. LANDASAN PRINSIP IMK

### 2.1 Model Interaksi

Interaksi pengguna dengan VeriText AI dianalisis memakai model siklus eksekusi dan evaluasi Norman. Pengguna merumuskan tujuan ("cek bab ini"), menentukan tindakan (unggah, pilih kedalaman), melakukan tindakan, lalu mempersepsi dan menafsirkan keluaran (skor dan sorotan) dan membandingkannya dengan tujuan. Dua jurang yang diwaspadai adalah jurang eksekusi (pengguna tidak tahu cara memperbaiki kalimat) dan jurang evaluasi (pengguna tidak paham arti skor). Dengan demikian, antarmuka dirancang agar status sistem selalu terlihat dan setiap skor disertai penjelasan dan tindakan lanjut.

### 2.2 Prinsip Desain

Evaluasi memakai 10 heuristik Nielsen. Prinsip pendukung yang dipakai: Delapan Aturan Emas Shneiderman (konsistensi, umpan balik informatif, pencegahan kesalahan, kemudahan membatalkan tindakan), prinsip persepsi dan pengelompokan Gestalt untuk tata letak laporan, serta prinsip aksesibilitas POUR (Perceivable, Operable, Understandable, Robust) pada WCAG.

### 2.3 Faktor Kognitif Pengguna

| Faktor | Implikasi pada VeriText AI |
|---|---|
| Beban kognitif intrinsik | Tiga skor, tiga kategori warna, dan tiga mode parafrase dapat membebani pemula. Perlu ringkasan satu kalimat arti skor dan legenda warna yang selalu terlihat |
| Memori kerja terbatas | Pengguna yang berpindah antara editor dan laporan perlu tautan "lihat di naskah" agar tidak mengingat posisi kalimat |
| Tekanan waktu dan kecemasan | Pengguna FREE cenderung mengejar satu angka. Prioritaskan kalimat Merah terlebih dahulu |
| Pengenalan lebih ringan dari pengingatan | Gunakan label teks dan legenda, bukan ikon tanpa keterangan |
| Persepsi warna | Sebagian pengguna buta warna. Kategori temuan perlu penanda non-warna |

---

## BAB 3. RISET PENGGUNA DAN ANALISIS KOMPETITOR

### 3.1 Metode dan Instrumen

Riset memakai wawancara semi-terstruktur 20-30 menit dengan minimal 5 calon pengguna (komposisi disarankan: 3 mahasiswa tingkat akhir untuk persona `FREE` dan 2 dosen, peneliti, atau mahasiswa pascasarjana untuk persona `PREMIUM`). Pertanyaan probing wajib: "Ceritakan kejadian terakhir yang Anda alami." Analisis memakai affinity diagram tema pain point, lalu dipetakan ke persona dan journey.

| No | Fokus | Pertanyaan |
|---|---|---|
| Q1 | Pain point | Ceritakan terakhir kali Anda mengecek orisinalitas tulisan. Alat apa yang dipakai dan bagaimana prosesnya? |
| Q2 | Pain point | Apa bagian paling menyulitkan atau membuat cemas dari proses itu? |
| Q3 | Transparansi skor | (Tunjukkan laporan contoh.) Apa arti angka dan warna ini? Kalimat mana yang paling perlu diperbaiki dahulu? |
| Q4 | Transparansi skor | Seberapa perlu Anda tahu alasan sebuah kalimat ditandai (sumber, alasan, persentase)? Informasi apa yang kurang? |
| Q5 | Kebutuhan parafrase | Jika kalimat ditandai, apa yang biasa Anda lakukan? Bagaimana perasaan Anda tentang bantuan AI untuk menulis ulang? |
| Q6 | Privasi | Apa kekhawatiran Anda saat mengunggah naskah ke layanan daring? |
| Q7 | Privasi | (Jelaskan hapus permanen dan tidak adanya pengambilan naskah ke korpus.) Seberapa yakin Anda, dan bukti apa yang dibutuhkan? |
| Q8 | Model akses | Pilih langganan bulanan atau token per pemakaian? Berapa biaya wajar untuk satu kali cek skripsi? |

**Skala Likert** (1 = sangat tidak setuju, 5 = sangat setuju):
- L1: "Saya paham arti skor dan warna pada laporan tanpa dibantu."
- L2: "Saya percaya naskah saya tidak akan dipakai pihak lain."
- L3: "Saya merasa nyaman membayar per token dibanding berlangganan."

### 3.2 Rekap Hasil Responden

| Kode | Alat yang dipakai | Pain point utama | L1 | L2 | L3 | Kutipan kunci |
|---|---|---|---|---|---|---|
| P1 | [Diisi setelah pengumpulan data nyata] | [Diisi setelah pengumpulan data nyata] | [Diisi] | [Diisi] | [Diisi] | [Diisi] |
| P2 | [Diisi setelah pengumpulan data nyata] | [Diisi setelah pengumpulan data nyata] | [Diisi] | [Diisi] | [Diisi] | [Diisi] |
| P3 | [Diisi setelah pengumpulan data nyata] | [Diisi setelah pengumpulan data nyata] | [Diisi] | [Diisi] | [Diisi] | [Diisi] |
| P4 | [Diisi setelah pengumpulan data nyata] | [Diisi setelah pengumpulan data nyata] | [Diisi] | [Diisi] | [Diisi] | [Diisi] |
| P5 | [Diisi setelah pengumpulan data nyata] | [Diisi setelah pengumpulan data nyata] | [Diisi] | [Diisi] | [Diisi] | [Diisi] |

Ringkasan tema dan rata-rata Likert: `[Diisi setelah pengumpulan data nyata]`. Keterbatasan yang harus dicantumkan: hanya 5 responden sehingga hasil bersifat eksploratif.

### 3.3 Protokol Anonimisasi dan Etika Riset

- Responden diberi kode P1 sampai P5. Nama, NIM, dan email hanya ada pada daftar kontak terpisah yang dihapus setelah laporan dinilai.
- Rekaman suara atau layar tidak boleh memuat naskah asli. Gunakan naskah contoh atau akun demo.
- Kutipan di laporan hanya memakai kode, tanpa institusi, program studi, atau dosen pembimbing.
- Data disimpan terenkripsi, hanya diakses tim, dan data mentah dihapus setelah penilaian.
- Peneliti bukan penilai responden, agar tidak ada tekanan hubungan dosen-mahasiswa.

**Teks persetujuan (informed consent).** "Anda diundang berpartisipasi dalam riset mata kuliah IMK (IF201427) tentang pengalaman memeriksa plagiarisme. Sesi berlangsung sekitar 30 menit. Partisipasi bersifat sukarela dan Anda boleh berhenti atau melewati pertanyaan kapan saja tanpa alasan. Identitas Anda diganti kode (misalnya P1) dan tidak muncul di laporan. Kami tidak meminta naskah pribadi; kami memakai naskah contoh. Data hanya dipakai untuk tugas ini dan dihapus setelah penilaian. Dengan menandatangani, Anda menyatakan memahami dan setuju. Kontak peneliti: [Diisi kontak tim]."

### 3.4 Analisis Kompetitor

Penilaian Turnitin, Grammarly, dan Quetext berasal dari pengetahuan umum tentang produk dan wajib diverifikasi ke situs resmi atau uji langsung. Tanggal akses: `[Diisi tanggal akses]`. Kolom VeriText AI diturunkan dari dokumen repositori.

| Dimensi | VeriText AI | Turnitin | Grammarly | Quetext |
|---|---|---|---|---|
| Fokus utama | Deteksi plagiarisme dan perbaikan di tempat untuk naskah akademik berbahasa Indonesia | Deteksi plagiarisme institusional | Penulisan dan tata bahasa, dengan fitur cek plagiarisme dan deteksi AI | Cek plagiarisme umum dengan persentase |
| Beban kognitif | Rendah-sedang: alur Periksa, Laporan, Perbaiki dalam satu ruang kerja. Risiko: 3 warna, 3 skor, 3 mode parafrase | Sedang-tinggi: laporan padat, banyak kategori sumber | Rendah: terintegrasi di editor, cek plagiarisme terpisah | Sedang: ringkas, sumber sulit ditelusuri |
| Transparansi | Tinggi: bobot skor terbuka (50/35/15), sorotan per kalimat, sumber cocok | Sedang: persentase dan sumber tampil, penjelasan algoritma terbatas | Rendah-sedang: alasan penandaan kurang rinci | Sedang: sumber tampil, bobot tidak dijelaskan |
| Model akses | Mandiri: 5 token gratis, Rp 2.000 per token, paket Rp 25.000 sampai Rp 150.000 | Umumnya lewat institusi, akses individu terbatas | Langganan, mata uang asing | Langganan atau kredit, mata uang asing |
| Kemampuan memperbaiki | Parafrase 3 mode, tanda Hijau, skor dihitung ulang | Tidak ada | Saran penulisan umum | Terbatas |
| Privasi dan UU PDP | Naskah tidak masuk korpus otomatis, hapus permanen berjenjang | `[Diisi setelah ditelaah]` | `[Diisi setelah ditelaah]` | `[Diisi setelah ditelaah]` |
| Bahasa dan lokalisasi | Antarmuka Indonesia, re-ranker IndoBERT, pembayaran lokal Midtrans | Multibahasa, lokalisasi harga terbatas | Dominan Inggris | Dominan Inggris |
| Bukti hasil | Sertifikat PDF ber-QR dan verifikasi publik (PREMIUM) | Laporan resmi institusi | Tidak ada sertifikat | Tidak ada sertifikat |

**Implikasi UX.** Keunggulan VeriText AI terletak pada penjelasan skor, perbaikan langsung di naskah, akses mandiri berbasis token, dan privasi yang dapat dibuktikan. Risiko yang diuji: kompleksitas istilah (leksikal, semantik, stilometri) bagi pemula dan kejelasan batas FREE dan PREMIUM.

---

## BAB 4. DOKUMEN UX: PERSONA DAN USER JOURNEY

Persona berikut merupakan hipotesis kerja yang disusun dari kebutuhan sistem. Kutipan dan atribut harus diperbarui dengan data riset Bab 3 (`[Diisi setelah pengumpulan data nyata]`).

### 4.1 Persona 1: Raka, Mahasiswa Tingkat Akhir (`FREE`)

| Atribut | Isi |
|---|---|
| Profil | 22 tahun, semester 8, menulis skripsi per bab, memakai laptop dan ponsel, koneksi kampus tidak stabil |
| Konteks | Dosen pembimbing meminta bukti orisinalitas per bab, tidak punya akses Turnitin pribadi |
| Goals | Mengecek cepat satu bab (di bawah 2.500 kata), mengetahui kalimat paling berisiko, menghemat biaya |
| Frustrations | Alat berbayar dalam dolar, hasil hanya persentase, takut naskah bocor, tenggat mepet |
| Faktor kognitif | Beban tinggi saat tenggat, cenderung mengejar satu angka, istilah "semantik" dan "stilometri" asing, mengandalkan warna sebagai petunjuk cepat, sering multitasking |
| Kebutuhan sistem | Peringatan jelas bila kata melebihi 2.500, verifikasi email sebelum memakai AI, laporan hanya dilihat di web |
| Kutipan (hipotetis, diganti data riset) | "Saya cuma mau tahu kalimat mana yang harus saya ubah." |

**Journey map Raka.**

| Tahap | Aksi dan rute | Emosi dan pain point | Peluang UX |
|---|---|---|---|
| 1. Sadar | Membuka beranda `/`, `/privasi` | Penasaran, curiga soal keamanan | Jelaskan 5 token gratis dan hapus permanen di bagian atas |
| 2. Daftar | `/register`, `/verifikasi-email` | Ingin cepat, kesal bila kode terlambat | Hitung mundur kirim ulang, pesan galat spesifik |
| 3. Orientasi | `/dashboard`, `/onboarding` | Bingung arti token | Penjelasan rumus biaya: 1 token per 2.500 kata |
| 4. Periksa | Unggah bab di `/periksa` | Cemas melebihi 2.500 kata | Estimasi biaya sebelum pemotongan, jalan keluar (pecah bab) |
| 5. Menunggu | Status di `/periksa` | Bosan, takut macet | Progres per langkah |
| 6. Membaca laporan | `/audits/:id` | Tegang, lalu bingung dengan 3 skor | Ringkasan satu kalimat arti skor, legenda warna selalu terlihat |
| 7. Perbaiki | Tulis ulang manual, percobaan AI | Frustrasi bila percobaan habis | Penjelasan jelas isi FREE dan PREMIUM tanpa tekanan |
| 8. Putuskan | `/billing`, `/riwayat` | Tidak bisa unduh PDF resmi | Jalur upgrade ringan |

### 4.2 Persona 2: Dr. Nadia, Peneliti dan Mahasiswa Pascasarjana (`PREMIUM`)

| Atribut | Isi |
|---|---|
| Profil | 31 tahun, kandidat doktor, menyusun tesis dan artikel jurnal, naskah panjang bersitasi |
| Konteks | Butuh bukti orisinalitas untuk submit jurnal dan sidang, sering merevisi berulang |
| Goals | Mengaudit naskah panjang (biaya maksimal 5 token), memperbaiki kalimat tanpa menjadikan tulisan datar, memperoleh sertifikat PDF ber-QR |
| Frustrations | Parafrase mengubah makna istilah teknis, tidak yakin skor benar-benar turun, khawatir naskah belum terbit bocor |
| Faktor kognitif | Beban tinggi pada naskah panjang, butuh penyaringan, toleran terhadap istilah teknis tetapi tidak terhadap alasan skor yang tidak jelas, menilai kredibilitas lewat bukti (sumber, kutipan, QR) |
| Kebutuhan sistem | Parafrase 3 mode dengan beberapa variasi dan prediksi skor, unduh PDF resmi, verifikasi publik, hapus permanen |
| Kutipan (hipotetis, diganti data riset) | "Saya perlu tahu persis kenapa kalimat ini ditandai, bukan sekadar angkanya." |

**Journey map Dr. Nadia.**

| Tahap | Aksi dan rute | Emosi dan pain point | Peluang UX |
|---|---|---|---|
| 1. Evaluasi | `/`, `/privasi`, `/ketentuan` | Skeptis soal data | Ringkasan kebijakan data yang singkat dan konkret |
| 2. Upgrade | Beli paket via Midtrans di `/billing` | Khawatir pembayaran gagal | Status pembayaran jelas, peran PREMIUM otomatis setelah settlement |
| 3. Unggah | Naskah panjang di `/periksa` | Cemas biaya membengkak | Estimasi biaya sebelum bayar, jelaskan batas 5 token |
| 4. Telaah | Menyaring kategori di `/audits/:id` | Terbebani volume data | Filter per kategori, tab Ringkasan, Sumber, Perbandingan |
| 5. Perbaiki | Pilih mode parafrase, bandingkan variasi | Takut makna berubah | Prediksi skor, pratinjau perbedaan, kalimat menjadi Hijau |
| 6. Konsultasi | Bertanya ke asisten di `/asisten` | Ragu pada jawaban AI | Kutipan sumber, persetujuan data ke penyedia AI |
| 7. Sertifikat | Unduh PDF, bagikan QR ke `/verify/:uuid` | Butuh bukti sah | Halaman verifikasi publik dengan catatan cakupan |
| 8. Penutup | Hapus naskah di `/riwayat`, `/akun` | Ingin kepastian | Beri tahu bahwa sertifikat naskah itu ikut tidak valid setelah dihapus |

**Insight UX lintas persona:** (1) jelaskan skor komposit dengan bahasa awam sebelum rincian teknis; (2) tampilkan peringatan biaya dan batas sebelum token dipotong; (3) buat batas FREE dan PREMIUM transparan; (4) tampilkan bukti privasi pada titik keputusan.

---

## BAB 5. PERANCANGAN PROTOTIPE

### 5.1 Alur Utama

Alur utama: Landing (`/`) lalu Registrasi (`/register`), verifikasi email (`/verifikasi-email`), Dashboard (`/dashboard`), Periksa (`/periksa`), Laporan (`/audits/:id`), Perbaikan (parafrase dan asisten), Billing (`/billing`), dan Riwayat (`/riwayat`). Titik keputusan kritis: estimasi biaya token sebelum pemotongan, dan pilihan kedalaman pemeriksaan.

### 5.2 Penanganan Kesalahan

| Situasi | Rancangan |
|---|---|
| Kegagalan pemuatan riwayat | Pesan dan tombol "Coba lagi" |
| Penghapusan akun | Pengguna harus mengetik kata "HAPUS" |
| Pembelian token | Ringkasan pesanan ditampilkan sebelum konfirmasi |
| Gagal masuk berulang | Banner peringatan dengan hitung mundur penguncian |
| Parafrase gagal | Pesan menyebut alasan sekaligus jalan keluar |
| Umpan balik umum | Toast untuk keberhasilan dan kegagalan |

Kelemahan penanganan kesalahan yang ditemukan dibahas pada Bab 6 (H5 dan H9).

### 5.3 Tampilan Responsif

Dokumen `index.html` memakai `lang="id"` dan viewport yang benar. Antarmuka dibangun dengan Tailwind CSS dengan sebagian besar tombol setinggi 44 sampai 48 px. Pemeriksaan responsif di peramban dan perangkat nyata `[Diisi setelah pengujian langsung]`.

### 5.4 Pemetaan Layar Kunci

| Layar | Rute | Fungsi utama | Prinsip IMK yang ditekankan |
|---|---|---|---|
| Landing | `/` | Memperkenalkan nilai, 5 token gratis, privasi | Kesesuaian dengan dunia nyata |
| Registrasi dan verifikasi | `/register`, `/verifikasi-email` | Pembuatan akun | Pencegahan error, pemulihan error |
| Periksa | `/periksa` | Unggah, estimasi biaya, pilih kedalaman | Visibilitas status, pencegahan error |
| Laporan | `/audits/:id` | Skor, sorotan, sumber, drawer rincian, parafrase | Pengenalan, transparansi, kontrol pengguna |
| Asisten | `/asisten` | Tanya jawab dengan kutipan | Bantuan dan dokumentasi |
| Billing | `/billing` | Beli token | Konsistensi, pencegahan error |
| Riwayat dan Akun | `/riwayat`, `/akun` | Pengelolaan dan hapus data | Kontrol pengguna, privasi |
| Verifikasi publik | `/verify/:uuid` | Pengecekan sertifikat QR | Kepercayaan |

Catatan: keberadaan layar Asisten harus dikonfirmasi terhadap versi kode terbaru, karena sebagian berkas fitur chat tercatat dihapus pada repositori.

### 5.5 Catatan Kebutuhan Prototipe Figma dan Version History

| Jenis | Cakupan minimum | Tautan | Status |
|---|---|---|---|
| Low-fidelity (wireframe) | Landing, Registrasi, Periksa, Laporan, Billing | `[Diisi tautan Figma]` | `[Diisi]` |
| High-fidelity (interaktif) | Alur utama 5.1 termasuk keadaan error dan keadaan kosong | `[Diisi tautan Figma]` | `[Diisi]` |

| Versi | Tanggal | Perubahan | Penulis |
|---|---|---|---|
| v0.1 | [Diisi] | [Diisi] | [Diisi] |
| v1.0 | [Diisi] | [Diisi] | [Diisi] |
| v1.1 (pasca Putaran 1) | [Diisi] | Perbaikan prioritas Severity 3 (Bab 8) | [Diisi] |

Setiap keputusan desain harus menaut ke temuan riset (Bab 3) atau evaluasi (Bab 6).

---

## BAB 6. EVALUASI HEURISTIK PUTARAN 1

### 6.1 Metode

Evaluator Utama memeriksa 96 berkas komponen `.vue` (sekitar 23 pada `views/` dan 73 pada `components/`) dengan pencarian pola ARIA, fokus, dan ukuran teks, serta membaca langsung sekitar 20 berkas utama dan dokumen `docs/UI_DESIGN_STANDARDS.md` dan `docs/design/DAFTAR-LAYAR.md`. Aplikasi tidak dijalankan di peramban sehingga semua temuan berasal dari pembacaan kode. Landing, Verify, tabel Admin, `useNotification`, dan `RegisterPasswordFields` belum diperiksa rinci.

Severity: 0 bukan masalah, 1 kosmetik, 2 minor, 3 major, 4 katastrofik. Skor kesiapan umum menurut Evaluator Utama: sekitar 62 dari 100. Tidak ada temuan Severity 4.

### 6.2 Kekuatan Antarmuka

- Atribut `lang="id"` dan viewport sudah benar (`index.html:2`).
- `prefers-reduced-motion` ditangani (`main.css:126`, `animations.css:81`).
- Komposabel `useModalA11y` lengkap (focus trap, Esc, kunci scroll, fokus kembali), tetapi baru dipakai di satu dari enam dialog.
- Tombol ikon-saja punya `aria-label` (`AuthSubmitButton.vue:22`, `GoogleAuthButton.vue:24`).
- Konfirmasi hapus akun meminta ketikan "HAPUS".
- Ada bilah progres bernilai (`ActiveAudits.vue:16`) dan alur coba-lagi (`RiwayatView.vue:63`).

### 6.3 Hasil Penilaian 10 Heuristik

| Heuristik | Acuan file:baris | Temuan | Sev | Rekomendasi |
|---|---|---|---|---|
| H1 Visibilitas status sistem | `ActiveAudits.vue:14-19`; `RiwayatView.vue:60`; `AuthAlertBanner.vue:20-25` | Progres persen, bilah progres, dan label tahap tersedia. Teks "Memuat..." tanpa `role="status"`. Hitung mundur penguncian di dalam `role="alert"` berubah tiap detik sehingga dapat diumumkan berulang oleh pembaca layar. Bilah progres tanpa nama aksesibel | 2 | Tambah `role="status"`, umumkan hitung mundur sekali, beri `aria-label` pada progressbar |
| H2 Kesesuaian dengan dunia nyata | `DocumentHighlights.vue:12-13`; `ScoreHeader.vue:68`; `ParaphrasePanel.vue:87-97` | Label "Kata sama", "Makna sama", "Pola AI", "Sudah diperbaiki" mudah dipahami. Istilah "Tulis ulang" bercampur dengan "parafrase". "Skor akhir" ambigu | 1 | Pilih satu istilah. Ganti "Skor akhir" dengan "Perkiraan kemiripan setelah dipakai" |
| H3 Kontrol dan kebebasan pengguna | `RiwayatView.vue:87,98`; `AuditDetailView.vue:63-75,125`; `ConfirmPurchase.vue:9`; `DeleteAccountCard.vue:49` | Dialog dapat ditutup dengan klik latar dan tombol Batal, tetapi `@keydown.esc` dipasang pada elemen yang tidak menerima fokus, dan dialog Riwayat serta Hapus Akun tidak punya handler Esc. Tidak ditemukan mekanisme urung setelah "Pakai di naskah" | 3 | Pakai `useModalA11y` di semua dialog (komponen `ModalShell`). Tambah "Urungkan" atau konfirmasi sebelum teks diganti |
| H4 Konsistensi dan standar | `RiwayatView.vue:92`; `ConfirmPurchase.vue:19`; `DeleteAccountCard.vue:58`; `docs/design/DAFTAR-LAYAR.md` | Tombol batal berlabel "Kembali" di satu tempat dan "Batal" di tempat lain. Enam implementasi dialog dengan perilaku dan z-index berbeda (60, 60, 100). `DAFTAR-LAYAR.md` masih memuat layar yang dilarang (bank korpus, suspend pengguna, konfigurasi algoritma) dan grup Chat AI yang sudah dihapus | 2 | Satu komponen `ModalShell`, samakan label, perbarui `DAFTAR-LAYAR.md` sesuai peran ADMIN baca-saja |
| H5 Pencegahan error | `RegisterForm.vue:26,37,45-56,80`; `DeleteAccountCard.vue:52-55`; `ConfirmPurchase.vue:17` | Konfirmasi ketik "HAPUS" dan ringkasan pembelian sudah baik. Namun `agreePDP` bernilai `true` sejak awal, padahal persetujuan harus tindakan afirmatif. Teks persetujuan tanpa tautan ke `/privasi` atau `/ketentuan`. Validasi hanya saat submit | 3 | Default `agreePDP` menjadi `false`, tautkan kebijakan privasi, beri petunjuk aturan sandi, validasi saat `blur` |
| H6 Mengenali daripada mengingat | `LoginForm.vue:79-80`; `RegisterForm.vue:84-85`; `DocumentHighlights.vue:119`; `NavAuthActions.vue:32` | Tombol Masuk dan Daftar hanya berupa ikon, sehingga pengguna baru tidak melihat teks aksi. Chip filter berfungsi sebagai legenda warna (positif) | 2 | Tampilkan teks pada tombol submit di layar lebar, revisi aturan "icon-only" pada `UI_DESIGN_STANDARDS.md` untuk aksi utama |
| H7 Fleksibilitas dan efisiensi | `DocumentHighlights.vue:139`; `FaqSection.vue:62`; `index.html` dan `App.vue` | Ada "Lompat ke sorotan berikutnya" (positif). Tidak ada skip link. FAQ terbuka lewat `@mouseenter`. Tab dan menu tidak mendukung tombol panah | 2 | Tambah skip link, pola panah dan Home/End, FAQ dengan klik dan Enter |
| H8 Estetika dan minimalis | `DrawerDetails.vue:40-87`; `ScoreHeader.vue:65` | Desain umumnya bersih. Drawer detail padat dengan teks 12 sampai 12,5 px | 1 | Naikkan teks pendukung ke 13 px atau lebih, kurangi paragraf informasi ganda |
| H9 Pemulihan dari error | `AuthField.vue:35,74`; `AuthAlertBanner.vue:29-30`; `RegisterForm.vue:37`; `ToastContainer.vue:43`; `ParaphrasePanel.vue:100` | "Coba lagi" dan alasan beserta jalan keluar pada parafrase sudah baik. Prop `invalid` hanya mengubah warna garis dan label, tanpa `aria-invalid` atau `aria-describedby`. Pesan "Silakan lengkapi semua kolom" tidak menyebut kolom. Toast dipotong dengan `truncate` | 3 | Tambah `aria-invalid`, `aria-describedby`, pesan per kolom, ganti `truncate` dengan `line-clamp-3`, tambah ikon error pada banner |
| H10 Bantuan dan dokumentasi | `TokenGuide.vue:33-34`; `RegisterForm.vue:80` | Panduan token dapat dibuka-tutup. Persetujuan tanpa tautan penjelasan. Tidak ada keterangan inline arti skor atau warna di laporan | 2 | Tautan "Apa artinya?" pada `ScoreHeader`, tautkan `/privasi` pada persetujuan |

### 6.4 Rekapitulasi Tiga Evaluator

Evaluator Utama adalah hasil pembacaan kode pada subbab 6.3. Kolom Evaluator Tambahan harus diisi setelah evaluasi independen oleh dua evaluator lain (disarankan menjalankan aplikasi langsung).

| Heuristik | Evaluator Utama | Evaluator Tambahan 1 | Evaluator Tambahan 2 | Rata-rata | Catatan konsensus |
|---|---|---|---|---|---|
| H1 | 2 | [Diisi setelah pengumpulan data nyata] | [Diisi setelah pengumpulan data nyata] | [Diisi] | [Diisi] |
| H2 | 1 | [Diisi] | [Diisi] | [Diisi] | [Diisi] |
| H3 | 3 | [Diisi] | [Diisi] | [Diisi] | [Diisi] |
| H4 | 2 | [Diisi] | [Diisi] | [Diisi] | [Diisi] |
| H5 | 3 | [Diisi] | [Diisi] | [Diisi] | [Diisi] |
| H6 | 2 | [Diisi] | [Diisi] | [Diisi] | [Diisi] |
| H7 | 2 | [Diisi] | [Diisi] | [Diisi] | [Diisi] |
| H8 | 1 | [Diisi] | [Diisi] | [Diisi] | [Diisi] |
| H9 | 3 | [Diisi] | [Diisi] | [Diisi] | [Diisi] |
| H10 | 2 | [Diisi] | [Diisi] | [Diisi] | [Diisi] |

Identitas evaluator tambahan: `[Diisi nama atau kode evaluator]`. Tingkat kesepakatan antar-evaluator: `[Diisi setelah pengumpulan data nyata]`.

---

## BAB 7. AUDIT AKSESIBILITAS DASAR DAN ETIKA

### 7.1 Kontras Warna (WCAG 1.4.3 dan 1.4.11)

Angka berikut adalah estimasi manual berdasarkan rumus luminans WCAG karena skrip kontras tidak dapat dijalankan. Verifikasi ulang dengan alat resmi diperlukan.

| Elemen | Warna dan sumber | Estimasi | Penilaian |
|---|---|---|---|
| Teks pada sorotan Merah, Oranye, Kuning, Hijau | `#14111C` pada `#FEE2E2`, `#FFEDD5`, `#FEF9C3`, `#DCFCE7` (`DocumentHighlights.vue:12-13`) | sekitar 15:1 | Lulus |
| Latar sorotan terhadap putih (non-teks) | Keempat latar di atas pada `#FFFFFF` | 1,07 sampai 1,22:1 | Gagal 1.4.11 (butuh 3:1). Antarsorotan nyaris tidak dapat dibedakan |
| Teks redup | `#5E5A6B` pada putih | sekitar 6,7:1 | Lulus |
| Placeholder pencarian | `#5E5A6B` opasitas 80% (`RiwayatFilters.vue:40`) | sekitar 4,2:1 | Sedikit di bawah 4,5:1 |
| Teal utama | `#0F766E` pada putih dan `#EBF8F6` | sekitar 5,5:1 dan 4,9:1 | Lulus |
| Amber sebagai teks | `#D97706` pada putih | sekitar 3,2:1 | Gagal untuk teks kecil. `ScoreHeader.vue:63` sudah memakai `#B45309` (sekitar 5:1) |
| Merah | `#B91C1C` pada putih | sekitar 6,5:1 | Lulus |
| Kuning diagnostik | `#F59E0B` atau `#EAB308` pada putih | sekitar 2:1 | Tidak boleh sebagai teks atau penanda tunggal |
| Batas radio | `#CBD5E1` (`DepthChoice.vue:32`) | sekitar 1,5:1 | Gagal 1.4.11 |
| Batas kolom pencarian | `#E6ECEB` (`RiwayatFilters.vue:29`) | sekitar 1,2:1 | Batas kurang terlihat |

**Penanda hanya warna (WCAG 1.4.1).** Segmen naskah (`DocumentHighlights.vue:128`) dibedakan hanya lewat latar berwarna dan berperan `role="button"` tanpa `aria-label` yang menyebut jenis temuan. Pengguna buta warna dan pembaca layar tidak mengetahui jenis temuan sebelum membuka drawer.

### 7.2 Ukuran Teks dan Target Sentuh

- Teks 12 sampai 12,5 px muncul 73 kali di 30 berkas (misalnya `DrawerDetails.vue:58-87`, `DepthChoice.vue:43`), sebagian memuat informasi penting seperti penjelasan biaya token.
- Teks 9 sampai 11 px hanya pada 4 elemen dekoratif (risiko kecil).
- Teks naskah 16 px dengan `leading-[1.7]` (`DocumentHighlights.vue:123`) sudah baik.
- Target sentuh di bawah 44 px: tutup toast `h-7 w-7` (`ToastContainer.vue:50`), tombol tampilkan sandi `h-8 w-8` (`AuthField.vue:40`), serta `h-9` pada `DropArea.vue:78,85`, `InvoiceList.vue:42`, `NavLinks.vue:12`. Semuanya masih di atas minimum WCAG 2.2 AA (24 px) tetapi di bawah panduan 44 px.

### 7.3 Navigasi Keyboard, ARIA, dan Dialog

**Fokus tidak terlihat** (`focus:outline-none` tanpa pengganti): `RiwayatFilters.vue:24`, `DepthChoice.vue:23`, `NavAuthActions.vue:49,61,78`. Pada `AuthField.vue:26`, indikator fokus tidak dapat dibedakan dari keadaan terisi. `Button.vue:70` memakai cincin fokus beropasitas 20% (kemungkinan kode mati, perlu dikonfirmasi).

| Dialog | File:baris | `role` dan `aria-modal` | Esc | Focus trap | Fokus awal dan kembali |
|---|---|---|---|---|---|
| Pratinjau sumber | `SourcePreviewModal.vue:22,69` | Ya | Ya | Ya | Ya |
| Batal dan hapus naskah | `RiwayatView.vue:87,98` | Ya | Tidak | Tidak | Tidak |
| Konfirmasi pembelian | `ConfirmPurchase.vue:9-10` | Ya | Tidak efektif | Tidak | Tidak |
| Hapus akun | `DeleteAccountCard.vue:49-50` | Ya | Tidak | Tidak | Tidak |
| Drawer rincian dan tulis ulang | `AuditDetailView.vue:125` | Ya | Tidak efektif | Tidak | Tidak |

"Tidak efektif" berarti handler `@keydown.esc` ada tetapi dipasang pada elemen latar yang tidak menerima fokus.

**Pola ARIA tidak lengkap:**
- `role="menu"` (`NavAuthActions.vue:37`, `ScoreHeader.vue:95`) tanpa navigasi panah dan fokus tidak kembali ke pemicu.
- `role="tablist"` (`DocumentHighlights.vue:106`, `RiwayatFilters.vue:17`, `ParaphrasePanel.vue:83`) tanpa `tabpanel`, `aria-controls`, dan navigasi panah.
- `role="button"` pada `SourcesPanel.vue:54` hanya merespons Enter, tidak Space.
- `ToastContainer.vue:27` memberi `role="status"` ke semua toast termasuk galat, dan ikon SVG tidak ber-`aria-hidden`.
- `ScoreHeader.vue:73-74` menaruh `<dd>` sebelum `<dt>`.
- Tidak ada skip link dan tidak ada gaya `:focus-visible` global.

### 7.4 Privasi Data Responden dan Kepatuhan UU PDP No. 27/2022

| Aspek | Penerapan |
|---|---|
| Data responden riset | Dianonimkan dengan kode P1 sampai P5, naskah asli tidak dipakai, data mentah dihapus setelah penilaian (Bab 3.3) |
| Persetujuan pengguna sistem | Persetujuan harus bersifat afirmatif. Temuan: kotak persetujuan tercentang sejak awal (`RegisterForm.vue:26`), perlu diperbaiki |
| Minimisasi dan tujuan | Naskah pengguna tidak pernah dimasukkan otomatis ke korpus |
| Hak penghapusan | Penghapusan naskah menghapus berkas fisik dan data turunan (dokumen, tugas audit, kalimat, laporan, sesi dan pesan chat) secara permanen |
| Transparansi | Kebijakan privasi (`/privasi`) dan ketentuan (`/ketentuan`) belum ditautkan pada teks persetujuan |
| Pengiriman data ke penyedia AI | Pengguna perlu diberi persetujuan sebelum data dikirim |

### 7.5 Keterbatasan Audit

Estimasi kontras belum diverifikasi alat, Landing, Verify, dan tabel Admin belum diperiksa mendalam, serta perilaku otomatis tutup toast (`useNotification`) belum diketahui.

---

## BAB 8. RENCANA TINDAK LANJUT PERBAIKAN DAN PENUTUP

### 8.1 Prioritas Severity 3 Menuju Putaran 2

| No | Temuan | Acuan | Tindakan perbaikan | Kriteria lulus Putaran 2 |
|---|---|---|---|---|
| 1 | Penanda temuan hanya berbasis warna | `DocumentHighlights.vue:11-14,128` | Tambah penanda non-warna (garis bawah berbeda atau ikon kecil), `aria-label` per segmen (misalnya "Kata sama, 85%: [kalimat]"), kontras latar 3:1 atau beri batas. Patuhi aturan warna pada standar UI | Kategori dapat dibedakan dalam tampilan skala abu-abu |
| 2 | Fokus keyboard tidak terlihat | `RiwayatFilters.vue:24`; `DepthChoice.vue:23`; `NavAuthActions.vue:49,61,78`; `AuthField.vue:26` | Ganti `focus:outline-none` dengan `focus-visible:ring-2`, pisahkan keadaan terfokus dari terisi | Seluruh kontrol fokusnya terlihat saat navigasi Tab |
| 3 | Dialog tanpa Esc, focus trap, fokus kembali | `RiwayatView.vue:87,98`; `ConfirmPurchase.vue:9`; `DeleteAccountCard.vue:49`; `AuditDetailView.vue:125` | Satu komponen `ModalShell` berbasis `useModalA11y`. Pada dialog hapus, tombol aman ("Kembali") menjadi fokus awal | Keenam dialog lulus uji Esc, Tab, dan fokus kembali |
| 4 | Persetujuan PDP tercentang sejak awal | `RegisterForm.vue:26,80` | Default `false`, tautkan `/privasi` dan `/ketentuan` | Pendaftaran tidak dapat dikirim tanpa centang aktif |
| 5 | Error form tidak terhubung ke kolom dan hanya berbasis warna | `AuthField.vue:35,74`; `RegisterForm.vue:37`; `AuthAlertBanner.vue:29` | Tambah `aria-invalid`, `aria-describedby`, pesan per kolom dengan ikon error, pesan menyebut kolom yang kurang | Pembaca layar membacakan galat per kolom |
| 6 | Tidak ada urung setelah "Pakai di naskah" | `AuditDetailView.vue:63-75`; `ParaphrasePanel.vue:103` | Tombol "Urungkan" atau konfirmasi sebelum penggantian. Verifikasi dahulu di peramban karena komponen atau endpoint lain mungkin sudah menyediakan urung | Pengguna dapat mengembalikan teks asli |

**Disarankan masuk Putaran 2 (Severity 2):** skip link, navigasi panah pada menu dan tab, Space pada `role="button"`, nama aksesibel progressbar, `role="alert"` untuk toast galat, `line-clamp` pengganti `truncate`, teks 12 sampai 12,5 px yang penting dinaikkan ke 13 px, dan pembaruan `DAFTAR-LAYAR.md`.

### 8.2 Rencana Evaluasi Putaran 2

1. Terapkan perbaikan prioritas dan perbarui prototipe Figma (versi v1.1).
2. Verifikasi kontras dengan alat resmi dan uji dengan pembaca layar serta navigasi keyboard.
3. Ulangi evaluasi heuristik oleh tiga evaluator, isi tabel 6.4, dan hitung kesepakatan.
4. Lakukan uji kegunaan dengan skenario tugas dan kuesioner SUS pada responden riset: `[Diisi setelah pengumpulan data nyata]`.

### 8.3 Penutup

Evaluasi Putaran 1 menunjukkan bahwa fondasi antarmuka VeriText AI sudah baik (bahasa, gerak tereduksi, komposabel dialog, konfirmasi penghapusan), tetapi aksesibilitas keyboard, penanda berbasis warna, penanganan error form, dan persetujuan data masih perlu diperbaiki. Enam temuan Severity 3 menjadi prioritas sebelum Putaran 2, dan tidak ada temuan Severity 4. Keterbatasan laporan ini: temuan berasal dari pembacaan kode, kontras masih estimasi, dan data responden serta evaluator tambahan belum dikumpulkan. Setelah data nyata terisi dan perbaikan diterapkan, laporan ini dapat dimutakhirkan menjadi laporan akhir yang utuh.

---

## DAFTAR PUSTAKA

1. Nielsen, J. (1994). *Usability Engineering*. Morgan Kaufmann. Serta "10 Usability Heuristics for User Interface Design", Nielsen Norman Group.
2. Nielsen, J. (1994). "Severity Ratings for Usability Problems", Nielsen Norman Group.
3. Norman, D. A. (2013). *The Design of Everyday Things* (edisi revisi). Basic Books.
4. Shneiderman, B., Plaisant, C., Cohen, M., Jacobs, S., dan Elmqvist, N. (2016). *Designing the User Interface* (edisi ke-6). Pearson.
5. Sweller, J. (1988). Cognitive load during problem solving: Effects on learning. *Cognitive Science*, 12(2).
6. W3C. (2018). *Web Content Accessibility Guidelines (WCAG) 2.1*. W3C Recommendation.
7. W3C. (2023). *Web Content Accessibility Guidelines (WCAG) 2.2*. W3C Recommendation.
8. Republik Indonesia. (2022). *Undang-Undang Nomor 27 Tahun 2022 tentang Pelindungan Data Pribadi*.
9. Dokumen internal proyek: `AGENTS.md`, `docs/BLUEPRINT.md`, `docs/API_CONTRACT.md`, `docs/UI_DESIGN_STANDARDS.md`, `docs/design/DAFTAR-LAYAR.md`.
