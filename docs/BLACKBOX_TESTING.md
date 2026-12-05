# Dokumen Pengujian Black-Box VeriText AI

Pengujian fungsional end-to-end berbasis antarmuka (UI) dan alur pengguna. Penguji hanya berinteraksi lewat browser, tanpa melihat kode sumber.

Fitur Chatbot (`/asisten`) sudah dihapus dan tidak diuji. Rute `/asisten` hanya diuji sebagai pengalihan ke `/dashboard` (kasus NAV-009).

---

## 0. Petunjuk Penggunaan

### 0.1 Cara mengisi
- Centang `- [x]` bila hasil aktual sama dengan Hasil yang Diharapkan.
- Bila gagal, biarkan `- [ ]` dan catat di tabel Catatan Cacat (bagian 11): ID Uji, hasil aktual, tangkapan layar.
- Setiap kasus uji memuat: **ID Uji**, **Skenario**, **Langkah Uji**, **Data Uji / Input**, **Hasil yang Diharapkan**.

### 0.2 Prasyarat lingkungan
| Komponen | Keterangan |
|---|---|
| Frontend | `http://localhost:5173` (`npm run dev`) |
| Backend | `http://localhost:8000` (`uvicorn app.main:app --port 8000`) |
| Worker | Celery worker aktif dan Redis berjalan (wajib untuk antrean audit) |
| Database | PostgreSQL 16 + pgvector, migrasi sudah `alembic upgrade head` |
| Midtrans | Kunci Sandbox terpasang; webhook dapat dijangkau (tunnel) |
| Email | SMTP atau log `[EMAIL DISPATCH]` di konsol backend untuk membaca kode OTP |
| Browser | Chrome terbaru, ditambah satu browser lain (Firefox/Safari) untuk uji silang |

### 0.3 Akun dan data uji baku
| Kode | Peran | Keterangan |
|---|---|---|
| U-FREE | FREE | Email terverifikasi, 5 token awal, `ai_trial_remaining = 3` |
| U-FREE-NEW | FREE | Akun baru, email belum diverifikasi |
| U-PREM | PREMIUM | Saldo token >= 20 |
| U-ADMIN | ADMIN | Akun admin |
| U-GOOGLE | FREE | Akun Google yang belum pernah terdaftar |

| Kode berkas | Isi | Ukuran |
|---|---|---|
| F-PDF-S | PDF teks, sekitar 800 kata | kecil |
| F-DOCX-S | DOCX, sekitar 800 kata | kecil |
| F-DOCX-2500 | DOCX tepat 2.500 kata | sedang |
| F-DOCX-2501 | DOCX 2.501 kata | sedang |
| F-DOCX-6000 | DOCX sekitar 6.000 kata (biaya 3 token) | sedang |
| F-PDF-15000 | PDF sekitar 15.000 kata (kena Token Cap 5) | besar |
| F-PDF-SCAN | PDF hasil pindai tanpa lapisan teks | kecil |
| F-DOCX-SHORT | DOCX kurang dari 50 kata | kecil |
| F-PDF-16MB | PDF lebih dari 15 MB | besar |
| F-TXT | Berkas `.txt` | kecil |
| F-FAKE | Berkas `.exe` yang diganti nama menjadi `.pdf` | kecil |
| F-PLAG | DOCX berisi kutipan nyata dari sumber web/korpus, ditambah beberapa paragraf hasil parafrase | sedang |

### 0.4 Ringkasan aturan bisnis yang diuji
- Biaya audit = `min(5, ceil(kata / 2500))` token, minimal 1 token.
- FREE: maksimal 2.500 kata per dokumen; naskah lebih panjang ditolak dan diarahkan ke Premium. Laporan hanya dapat dilihat di web.
- Berkas maksimal 15 MB; format `.pdf` dan `.docx`; naskah minimal 50 kata.
- Komposit = 0,50 Leksikal + 0,35 Semantik + 0,15 Stilometri.
- Tag kalimat: RED (leksikal >= 80%), ORANGE (semantik >= 75%), YELLOW (anomali stilometri/AI), RESOLVED_GREEN (sudah diparafrase).
- Pembelian satuan Rp 2.000 per token (5 sampai 500 token). Paket: Starter 15 token Rp 25.000; Skripsi Pro 50 token Rp 65.000; Riset Intensif 150 token Rp 150.000.
- Kunci akun 15 menit setelah 5 kali salah sandi. Kode OTP dibatasi 5 percobaan salah. Tautan/kode reset berlaku 1 jam.
- Kata sandi minimal 8 karakter.

---

## 1. Autentikasi

### 1.1 Registrasi

- [ ] **AUTH-001** - Registrasi sukses dengan data valid
  - **Langkah Uji:** 1) Buka `/register`. 2) Isi nama, email, kata sandi, konfirmasi sandi. 3) Centang persetujuan. 4) Klik tombol daftar.
  - **Data Uji / Input:** Nama `Budi Santoso`; email `budi.santoso23@gmail.com`; sandi `Rahasia123`
  - **Hasil yang Diharapkan:** Akun terbentuk dengan peran FREE, saldo 5 token, `ai_trial_remaining = 3`. Pengguna diarahkan ke `/verifikasi-email` dan kode 6 digit dikirim ke email.

- [ ] **AUTH-002** - Validasi kolom wajib kosong
  - **Langkah Uji:** Buka `/register`, biarkan semua kolom kosong, klik daftar.
  - **Data Uji / Input:** Semua kolom kosong
  - **Hasil yang Diharapkan:** Pesan validasi tampil di kolom terkait; tidak ada permintaan yang menghasilkan akun baru.

- [ ] **AUTH-003** - Kata sandi kurang dari 8 karakter
  - **Langkah Uji:** Isi data valid, kecuali sandi pendek, lalu kirim.
  - **Data Uji / Input:** Sandi `Abc123` (6 karakter)
  - **Hasil yang Diharapkan:** Pesan "Kata sandi minimal 8 karakter demi keamanan akun." Pendaftaran tidak diproses.

- [ ] **AUTH-004** - Konfirmasi sandi tidak cocok
  - **Langkah Uji:** Isi sandi dan konfirmasi dengan nilai berbeda, lalu kirim.
  - **Data Uji / Input:** Sandi `Rahasia123`; konfirmasi `Rahasia124`
  - **Hasil yang Diharapkan:** Pesan bahwa konfirmasi tidak cocok; pendaftaran tidak diproses.

- [ ] **AUTH-005** - Persetujuan syarat tidak dicentang
  - **Langkah Uji:** Isi data valid, jangan centang persetujuan, kirim.
  - **Data Uji / Input:** Data valid tanpa centang
  - **Hasil yang Diharapkan:** Pendaftaran tertahan dengan pesan agar menyetujui ketentuan; tautan `/ketentuan` dan `/privasi` dapat dibuka.

- [ ] **AUTH-006** - Email sudah terdaftar dan terverifikasi
  - **Langkah Uji:** Daftar dengan email milik U-FREE.
  - **Data Uji / Input:** Email U-FREE
  - **Hasil yang Diharapkan:** Ditolak dengan pesan email sudah digunakan; tidak ada akun ganda.

- [ ] **AUTH-007** - Nama terlalu pendek
  - **Langkah Uji:** Isi nama 1 karakter, kolom lain valid, kirim.
  - **Data Uji / Input:** Nama `A`
  - **Hasil yang Diharapkan:** Ditolak karena nama minimal 2 karakter.

### 1.2 Validasi email ketat (aturan Gmail)

Aturan: format `lokal@domain`; bagian lokal hanya `a-z A-Z 0-9 _ . + -`; untuk `gmail.com` dan `googlemail.com`, bagian lokal hanya huruf, angka, titik; panjang tanpa titik 6 sampai 30; titik tidak boleh di awal, di akhir, atau berturut-turut.

- [ ] **AUTH-008** - Gmail dengan simbol khusus ditolak
  - **Langkah Uji:** Daftar dengan email Gmail yang memuat tanda `+`, `_`, atau `-`.
  - **Data Uji / Input:** `budi+tes@gmail.com`; `budi_santoso@gmail.com`; `budi-santoso@gmail.com`
  - **Hasil yang Diharapkan:** Setiap input ditolak dengan pesan "Alamat Gmail hanya boleh memuat huruf (a-z), angka (0-9), dan titik (.)".

- [ ] **AUTH-009** - Gmail terlalu pendek
  - **Langkah Uji:** Daftar dengan nama pengguna Gmail 5 karakter (tanpa titik).
  - **Data Uji / Input:** `abcde@gmail.com`; `a.b.c.d.e@gmail.com` (5 karakter murni)
  - **Hasil yang Diharapkan:** Ditolak: "Nama pengguna Gmail harus terdiri dari 6 hingga 30 karakter."

- [ ] **AUTH-010** - Gmail batas bawah 6 karakter diterima
  - **Langkah Uji:** Daftar dengan nama pengguna Gmail tepat 6 karakter.
  - **Data Uji / Input:** `abcdef@gmail.com`
  - **Hasil yang Diharapkan:** Lolos validasi email dan pendaftaran berlanjut.

- [ ] **AUTH-011** - Gmail terlalu panjang
  - **Langkah Uji:** Daftar dengan nama pengguna Gmail 31 karakter tanpa titik.
  - **Data Uji / Input:** `abcdefghijklmnopqrstuvwxyzabcde@gmail.com` (31 karakter)
  - **Hasil yang Diharapkan:** Ditolak dengan pesan rentang 6 sampai 30 karakter. Versi 30 karakter diterima.

- [ ] **AUTH-012** - Titik di awal, akhir, atau berturut-turut
  - **Langkah Uji:** Daftar dengan tiga variasi email Gmail berikut.
  - **Data Uji / Input:** `.budisantoso@gmail.com`; `budisantoso.@gmail.com`; `budi..santoso@gmail.com`
  - **Hasil yang Diharapkan:** Semua ditolak: "Titik pada alamat Gmail tidak boleh di awal, di akhir, atau berturut-turut."

- [ ] **AUTH-013** - Titik tunggal di tengah diterima
  - **Langkah Uji:** Daftar dengan email Gmail bertitik tunggal di tengah.
  - **Data Uji / Input:** `budi.santoso@gmail.com`
  - **Hasil yang Diharapkan:** Diterima.

- [ ] **AUTH-014** - Format email umum tidak valid
  - **Langkah Uji:** Isi email salah format satu per satu.
  - **Data Uji / Input:** `budi.gmail.com`; `budi@@gmail.com`; `budi@gmail`; `@gmail.com`; `bu di@gmail.com`; `budi!@kampus.ac.id`
  - **Hasil yang Diharapkan:** Semua ditolak dengan pesan format tidak valid atau karakter khusus tidak diizinkan.

- [ ] **AUTH-015** - Email non-Gmail dengan simbol standar diterima
  - **Langkah Uji:** Daftar dengan domain non-Gmail yang memuat `_`, `+`, `-`.
  - **Data Uji / Input:** `budi_santoso+uji@kampus.ac.id`
  - **Hasil yang Diharapkan:** Diterima (aturan 6-30 karakter hanya berlaku untuk Gmail).

- [ ] **AUTH-016** - Huruf besar pada domain dinormalisasi
  - **Langkah Uji:** Daftar dengan domain huruf besar, lalu login dengan huruf kecil.
  - **Data Uji / Input:** `budi.santoso23@GMAIL.COM`
  - **Hasil yang Diharapkan:** Terdaftar tanpa duplikasi; login dengan `budi.santoso23@gmail.com` berhasil.

### 1.3 Verifikasi OTP 6 digit

- [ ] **AUTH-017** - Verifikasi dengan kode benar
  - **Langkah Uji:** Setelah registrasi, buka kotak masuk (atau log backend), masukkan 6 digit di `/verifikasi-email`, kirim.
  - **Data Uji / Input:** Kode OTP dari email U-FREE-NEW
  - **Hasil yang Diharapkan:** Email berstatus terverifikasi, pengguna masuk ke dashboard, token awal dan kuota trial dapat dipakai.

- [ ] **AUTH-018** - Kode salah
  - **Langkah Uji:** Masukkan kode yang keliru.
  - **Data Uji / Input:** `000000`
  - **Hasil yang Diharapkan:** Pesan kode salah; pengguna tetap di halaman verifikasi.

- [ ] **AUTH-019** - Kode kedaluwarsa
  - **Langkah Uji:** Tunggu melewati masa berlaku kode, lalu kirim kode lama.
  - **Data Uji / Input:** Kode lama yang sudah kedaluwarsa
  - **Hasil yang Diharapkan:** Ditolak dengan pesan kedaluwarsa dan petunjuk meminta kode baru.

- [ ] **AUTH-020** - Batas percobaan salah (5 kali)
  - **Langkah Uji:** Kirim kode salah berturut-turut 5 kali, lalu kirim kode benar.
  - **Data Uji / Input:** 5 kode acak salah, lalu kode benar
  - **Hasil yang Diharapkan:** Setelah batas tercapai, percobaan berikutnya diblokir sementara (termasuk dengan kode benar) sampai masa tunggu berakhir atau kode baru diminta.

- [ ] **AUTH-021** - Kirim ulang kode dan pembatasan frekuensi
  - **Langkah Uji:** Klik kirim ulang kode berulang kali dalam waktu singkat.
  - **Data Uji / Input:** Klik kirim ulang 4 kali berturut-turut
  - **Hasil yang Diharapkan:** Tiga permintaan pertama sukses; berikutnya ditolak "Terlalu sering meminta kode. Tunggu sebentar." Kode lama tidak berlaku setelah kode baru diterbitkan.

- [ ] **AUTH-022** - Input OTP tidak valid secara format
  - **Langkah Uji:** Masukkan karakter non-angka atau kurang dari 6 digit.
  - **Data Uji / Input:** `12ab56`; `123`; `1234567`
  - **Hasil yang Diharapkan:** Tombol kirim tertahan atau pesan format; tidak ada verifikasi.

- [ ] **AUTH-023** - Akses fitur sebelum verifikasi email
  - **Langkah Uji:** Login sebagai U-FREE-NEW lalu coba buka `/periksa` dan jalankan audit atau parafrase.
  - **Data Uji / Input:** U-FREE-NEW
  - **Hasil yang Diharapkan:** Pengguna diarahkan ke verifikasi atau aksi ditolak dengan pesan perlu verifikasi; token dan kuota trial tidak terpakai.

### 1.4 Daftar ulang email belum terverifikasi

- [ ] **AUTH-024** - Daftar ulang dengan email yang belum terverifikasi
  - **Langkah Uji:** Daftar dengan email U-FREE-NEW (akun belum diverifikasi) menggunakan nama dan sandi baru.
  - **Data Uji / Input:** Email U-FREE-NEW; sandi baru `SandiBaru456`
  - **Hasil yang Diharapkan:** Pendaftaran diterima untuk akun yang sama (tidak ada baris ganda), data diperbarui, kode OTP baru dikirim, kode lama tidak berlaku.

- [ ] **AUTH-025** - Login dengan sandi baru setelah daftar ulang
  - **Langkah Uji:** Verifikasi OTP baru, lalu login.
  - **Data Uji / Input:** Sandi `SandiBaru456`
  - **Hasil yang Diharapkan:** Login berhasil dengan sandi baru; sandi lama ditolak.

- [ ] **AUTH-026** - Email terverifikasi tidak dapat didaftarkan ulang
  - **Langkah Uji:** Ulangi AUTH-006 setelah AUTH-025.
  - **Data Uji / Input:** Email yang sudah terverifikasi
  - **Hasil yang Diharapkan:** Ditolak; sandi dan data akun lama tidak berubah.

### 1.5 Login, Ingat Sesi Saya, dan Lockout

- [ ] **AUTH-027** - Login sukses
  - **Langkah Uji:** Buka `/login`, isi kredensial valid, klik masuk.
  - **Data Uji / Input:** U-FREE
  - **Hasil yang Diharapkan:** Diarahkan ke `/dashboard`; Navbar menampilkan menu pengguna.

- [ ] **AUTH-028** - Kredensial salah
  - **Langkah Uji:** Login dengan sandi salah; lalu dengan email tidak terdaftar.
  - **Data Uji / Input:** U-FREE + sandi salah; `tidakada99@gmail.com`
  - **Hasil yang Diharapkan:** Pesan galat generik yang sama untuk kedua kasus (tidak membocorkan keberadaan akun).

- [ ] **AUTH-029** - Ingat Sesi Saya dicentang
  - **Langkah Uji:** Login dengan kotak dicentang, tutup seluruh jendela browser, buka kembali `/dashboard`.
  - **Data Uji / Input:** U-FREE, centang aktif
  - **Hasil yang Diharapkan:** Sesi tetap aktif (cookie refresh persisten, masa 7 hari) tanpa login ulang.

- [ ] **AUTH-030** - Ingat Sesi Saya tidak dicentang
  - **Langkah Uji:** Login tanpa centang, tutup seluruh jendela browser, buka kembali `/dashboard`.
  - **Data Uji / Input:** U-FREE, centang nonaktif
  - **Hasil yang Diharapkan:** Sesi berakhir bersama browser; pengguna diarahkan ke `/login`.

- [ ] **AUTH-031** - Kunci akun setelah 5 kali salah sandi
  - **Langkah Uji:** Login dengan sandi salah 5 kali berturut-turut, lalu login dengan sandi benar.
  - **Data Uji / Input:** U-FREE + 5 sandi salah, lalu sandi benar
  - **Hasil yang Diharapkan:** Login sandi benar ditolak selama masa kunci (15 menit) dengan galat generik. Setelah masa kunci berakhir, login sandi benar berhasil dan penghitung salah direset.

- [ ] **AUTH-032** - Pembatasan laju login
  - **Langkah Uji:** Kirim banyak percobaan login dalam 1 menit dari satu IP.
  - **Data Uji / Input:** Lebih dari 10 percobaan dalam 1 menit
  - **Hasil yang Diharapkan:** Muncul pesan "Terlalu banyak percobaan masuk. Silakan coba lagi dalam 1 menit." Setelah jeda, login normal kembali.

- [ ] **AUTH-033** - Halaman khusus tamu saat sudah login
  - **Langkah Uji:** Saat login, buka `/login` dan `/register`.
  - **Data Uji / Input:** Sesi U-FREE aktif
  - **Hasil yang Diharapkan:** Pengguna dialihkan ke dashboard.

- [ ] **AUTH-034** - Halaman terproteksi saat belum login
  - **Langkah Uji:** Tanpa login, buka `/dashboard`, `/periksa`, `/riwayat`, `/akun`, `/billing`, `/audits/<id>`.
  - **Data Uji / Input:** Sesi kosong
  - **Hasil yang Diharapkan:** Dialihkan ke `/login`; setelah login tidak ada data pengguna sebelumnya yang bocor.

- [ ] **AUTH-035** - Akun nonaktif
  - **Langkah Uji:** Login dengan akun yang berstatus nonaktif (siapkan lewat basis data).
  - **Data Uji / Input:** Akun `is_active = false`
  - **Hasil yang Diharapkan:** Ditolak dengan pesan akun nonaktif; tidak ada sesi terbentuk.

### 1.6 Lupa dan Reset Kata Sandi

- [ ] **AUTH-036** - Permintaan reset untuk email terdaftar
  - **Langkah Uji:** Buka `/forgot-password`, isi email, kirim.
  - **Data Uji / Input:** Email U-FREE
  - **Hasil yang Diharapkan:** Pesan netral "jika email terdaftar, instruksi dikirim"; email berisi kode OTP dan tautan `/reset-password?otp=...&email=...`.

- [ ] **AUTH-037** - Permintaan reset untuk email tidak terdaftar
  - **Langkah Uji:** Kirim email yang tidak ada.
  - **Data Uji / Input:** `tidakada99@gmail.com`
  - **Hasil yang Diharapkan:** Pesan yang sama persis dengan AUTH-036; tidak ada email dikirim; tidak membocorkan keberadaan akun.

- [ ] **AUTH-038** - Reset dengan OTP benar dan sandi baru
  - **Langkah Uji:** Buka tautan dari email (atau isi kode manual), masukkan sandi baru, kirim, lalu login.
  - **Data Uji / Input:** OTP valid; sandi baru `Baru12345`
  - **Hasil yang Diharapkan:** Sandi berubah; login dengan sandi baru berhasil, sandi lama ditolak; sesi lama pada perangkat lain tidak berlaku lagi.

- [ ] **AUTH-039** - Tolak sandi baru yang sama dengan sandi lama
  - **Langkah Uji:** Pada form reset, isi sandi baru sama dengan sandi saat ini.
  - **Data Uji / Input:** Sandi baru = sandi lama U-FREE
  - **Hasil yang Diharapkan:** Ditolak: "Kata sandi baru tidak boleh sama dengan kata sandi lama."

- [ ] **AUTH-040** - Sandi baru kurang dari 8 karakter
  - **Langkah Uji:** Isi sandi baru pendek pada form reset.
  - **Data Uji / Input:** `Ab1`
  - **Hasil yang Diharapkan:** Ditolak; sandi tidak berubah.

- [ ] **AUTH-041** - OTP atau tautan tidak valid
  - **Langkah Uji:** Gunakan OTP salah; lalu buka `/reset-password` tanpa parameter.
  - **Data Uji / Input:** `123456`; URL tanpa parameter
  - **Hasil yang Diharapkan:** Pesan token atau kode tidak valid/kedaluwarsa, atau pesan wajib mengisi kode; sandi tidak berubah.

- [ ] **AUTH-042** - Tautan reset sekali pakai
  - **Langkah Uji:** Setelah AUTH-038 berhasil, pakai ulang OTP/tautan yang sama.
  - **Data Uji / Input:** OTP yang sudah dipakai
  - **Hasil yang Diharapkan:** Ditolak karena sudah digunakan.

- [ ] **AUTH-043** - Tautan reset kedaluwarsa (1 jam)
  - **Langkah Uji:** Pakai OTP setelah lebih dari 1 jam.
  - **Data Uji / Input:** OTP berumur lebih dari 1 jam
  - **Hasil yang Diharapkan:** Ditolak karena kedaluwarsa; pengguna diarahkan meminta ulang.

- [ ] **AUTH-044** - Pembatasan percobaan OTP reset
  - **Langkah Uji:** Kirim OTP salah 5 kali, lalu OTP benar.
  - **Data Uji / Input:** 5 OTP salah, lalu OTP benar
  - **Hasil yang Diharapkan:** Diblokir sementara; permintaan reset baru diperlukan.

### 1.7 Google OAuth

- [ ] **AUTH-045** - Daftar dan masuk lewat Google (akun baru)
  - **Langkah Uji:** Klik tombol Google di `/register` atau `/login`, pilih akun Google baru, setujui.
  - **Data Uji / Input:** U-GOOGLE
  - **Hasil yang Diharapkan:** Kembali ke `/auth/callback`, lalu ke `/onboarding` (bila profil belum lengkap) atau `/dashboard`; akun FREE dengan 5 token dan trial 3x.

- [ ] **AUTH-046** - Masuk lewat Google untuk akun yang sudah ada
  - **Langkah Uji:** Login Google dengan akun Google yang sudah pernah terdaftar.
  - **Data Uji / Input:** U-GOOGLE (kedua kali)
  - **Hasil yang Diharapkan:** Masuk ke dashboard tanpa membuat akun ganda; saldo token dan riwayat utuh.

- [ ] **AUTH-047** - Pembatalan pada layar persetujuan Google
  - **Langkah Uji:** Klik tombol Google lalu batalkan di layar Google.
  - **Data Uji / Input:** Tekan Batal/Tolak
  - **Hasil yang Diharapkan:** Kembali ke halaman auth dengan pesan galat yang jelas; tidak ada sesi terbentuk.

- [ ] **AUTH-048** - Email Google sama dengan akun sandi
  - **Langkah Uji:** Login Google memakai email yang sudah terdaftar secara manual (dan sudah terverifikasi).
  - **Data Uji / Input:** Email U-FREE di Google
  - **Hasil yang Diharapkan:** Akun tidak terduplikasi; perilaku penautan mengikuti kebijakan sistem (masuk ke akun yang sama atau ditolak dengan pesan jelas). Catat perilaku aktual.

- [ ] **AUTH-049** - Kode callback tidak valid
  - **Langkah Uji:** Buka `/auth/callback?code=ngawur` langsung.
  - **Data Uji / Input:** `code=ngawur`
  - **Hasil yang Diharapkan:** Pesan galat dan pengalihan ke `/login`; tidak ada sesi.

---

## 2. Dashboard dan Navigasi 3-Role

- [ ] **NAV-001** - Navbar tamu
  - **Langkah Uji:** Buka `/` tanpa login.
  - **Data Uji / Input:** Tanpa sesi
  - **Hasil yang Diharapkan:** Tampil tombol Masuk dan Daftar; tidak ada menu Periksa, Riwayat, Akun, atau Admin. Tidak ada menu Asisten.

- [ ] **NAV-002** - Navbar FREE
  - **Langkah Uji:** Login U-FREE dan periksa menu.
  - **Data Uji / Input:** U-FREE
  - **Hasil yang Diharapkan:** Menu Ringkasan, Periksa, Riwayat, Token/Billing, Akun tersedia; tidak ada menu Admin dan tidak ada menu Asisten.

- [ ] **NAV-003** - Navbar PREMIUM
  - **Langkah Uji:** Login U-PREM dan periksa menu.
  - **Data Uji / Input:** U-PREM
  - **Hasil yang Diharapkan:** Menu sama dengan FREE; lencana atau status paket menunjukkan Premium.

- [ ] **NAV-004** - Navbar ADMIN
  - **Langkah Uji:** Login U-ADMIN.
  - **Data Uji / Input:** U-ADMIN
  - **Hasil yang Diharapkan:** Menu Admin (Ringkasan, Pengguna, Transaksi, Aktivitas, Sistem); tidak ada menu Periksa/Riwayat/Billing pengguna.

- [ ] **NAV-005** - Pembatasan rute berdasarkan peran (FREE ke admin)
  - **Langkah Uji:** Login U-FREE, buka `/admin`, `/admin/pengguna`, `/admin/transaksi`, `/admin/aktivitas`, `/admin/sistem`.
  - **Data Uji / Input:** U-FREE
  - **Hasil yang Diharapkan:** Setiap rute ditolak dan dialihkan ke `/dashboard` (atau halaman izin) dengan notifikasi; tidak ada data admin tampil.

- [ ] **NAV-006** - Pembatasan rute ADMIN ke halaman pengguna
  - **Langkah Uji:** Login U-ADMIN, buka `/dashboard`, `/periksa`, `/riwayat`, `/billing`, `/akun`.
  - **Data Uji / Input:** U-ADMIN
  - **Hasil yang Diharapkan:** Dialihkan ke `/admin`.

- [ ] **NAV-007** - Ringkasan dashboard
  - **Langkah Uji:** Buka `/dashboard` sebagai U-FREE.
  - **Data Uji / Input:** U-FREE yang sudah memiliki beberapa audit
  - **Hasil yang Diharapkan:** Kartu ringkasan (saldo token, jumlah audit, skor terakhir, kuota trial) sesuai data; daftar audit aktif memuat tugas yang sedang berjalan.

- [ ] **NAV-008** - Dashboard akun baru tanpa riwayat
  - **Langkah Uji:** Login akun yang baru diverifikasi.
  - **Data Uji / Input:** U-FREE-NEW setelah verifikasi
  - **Hasil yang Diharapkan:** Keadaan kosong yang ramah; saldo 5 token; ajakan memulai pemeriksaan; modal sambutan tampil sekali.

- [ ] **NAV-009** - Rute Asisten dialihkan
  - **Langkah Uji:** Buka `/asisten` langsung di bilah alamat.
  - **Data Uji / Input:** URL `/asisten` (login dan tidak login)
  - **Hasil yang Diharapkan:** Dialihkan ke `/dashboard` (atau `/login` bila belum masuk); tidak ada antarmuka chat.

- [ ] **NAV-010** - Halaman tidak ditemukan
  - **Langkah Uji:** Buka rute acak.
  - **Data Uji / Input:** `/halaman-ngawur`
  - **Hasil yang Diharapkan:** Halaman 404 dengan tautan kembali.

- [ ] **NAV-011** - Halaman publik
  - **Langkah Uji:** Tanpa login, buka `/`, `/privasi`, `/ketentuan`, `/verify`.
  - **Data Uji / Input:** Tanpa sesi
  - **Hasil yang Diharapkan:** Semua dapat diakses tanpa login dan tampil utuh.

- [ ] **NAV-012** - Navigasi seluler
  - **Langkah Uji:** Perkecil jendela ke 375 px, buka menu seluler, telusuri tiap menu.
  - **Data Uji / Input:** Lebar 375 px
  - **Hasil yang Diharapkan:** Menu seluler terbuka/tertutup normal; semua tautan berfungsi; tidak ada konten terpotong.

- [ ] **NAV-013** - Pemulihan sesi saat muat ulang
  - **Langkah Uji:** Saat login, tekan muat ulang di `/riwayat`.
  - **Data Uji / Input:** Sesi aktif (Ingat Sesi aktif)
  - **Hasil yang Diharapkan:** Tetap di `/riwayat` tanpa kilatan halaman login.

---

## 3. Unggah Naskah dan Antrean Audit

- [ ] **UPL-001** - Unggah PDF lewat pemilih berkas
  - **Langkah Uji:** Buka `/periksa`, klik area unggah, pilih berkas.
  - **Data Uji / Input:** F-PDF-S
  - **Hasil yang Diharapkan:** Berkas tampil; ringkasan menampilkan jumlah kata dan biaya 1 token.

- [ ] **UPL-002** - Unggah DOCX lewat seret-lepas
  - **Langkah Uji:** Seret berkas ke area unggah.
  - **Data Uji / Input:** F-DOCX-S
  - **Hasil yang Diharapkan:** Berkas diterima; estimasi kata dan biaya tampil.

- [ ] **UPL-003** - Format tidak didukung
  - **Langkah Uji:** Unggah `.txt`.
  - **Data Uji / Input:** F-TXT
  - **Hasil yang Diharapkan:** Ditolak dengan pesan format tidak didukung; tidak ada token terpotong.

- [ ] **UPL-004** - Berkas palsu (ekstensi tidak sesuai isi)
  - **Langkah Uji:** Unggah berkas yang ekstensinya `.pdf` namun isinya bukan PDF.
  - **Data Uji / Input:** F-FAKE
  - **Hasil yang Diharapkan:** Ditolak setelah pemeriksaan isi berkas; tidak ada dokumen tersimpan.

- [ ] **UPL-005** - Ukuran melebihi 15 MB
  - **Langkah Uji:** Unggah berkas lebih dari 15 MB.
  - **Data Uji / Input:** F-PDF-16MB
  - **Hasil yang Diharapkan:** Ditolak dengan pesan batas 15 MB.

- [ ] **UPL-006** - Naskah terlalu pendek
  - **Langkah Uji:** Unggah naskah kurang dari 50 kata.
  - **Data Uji / Input:** F-DOCX-SHORT
  - **Hasil yang Diharapkan:** Ditolak: "Naskah terlalu pendek ... Minimal 50 kata agar dapat dianalisis." Tidak ada biaya.

- [ ] **UPL-007** - PDF pindai tanpa teks
  - **Langkah Uji:** Unggah PDF gambar.
  - **Data Uji / Input:** F-PDF-SCAN
  - **Hasil yang Diharapkan:** Pesan jelas bahwa teks tidak terbaca; tidak ada biaya.

- [ ] **UPL-008** - Estimasi biaya per rentang kata
  - **Langkah Uji:** Unggah naskah berbagai panjang sebagai U-PREM dan baca estimasi sebelum memulai.
  - **Data Uji / Input:** 800 kata -> 1; 2.500 -> 1; 2.501 -> 2; 6.000 -> 3; 12.500 -> 5; 15.000 -> 5 (cap)
  - **Hasil yang Diharapkan:** Biaya sesuai `min(5, ceil(kata/2500))`; teks bantuan "1 token untuk tiap 2.500 kata, maksimal 5 token per naskah" tampil.

- [ ] **UPL-009** - FREE: tepat 2.500 kata diizinkan
  - **Langkah Uji:** Unggah sebagai U-FREE lalu mulai periksa.
  - **Data Uji / Input:** F-DOCX-2500
  - **Hasil yang Diharapkan:** Diterima; biaya 1 token.

- [ ] **UPL-010** - FREE: 2.501 kata ditolak
  - **Langkah Uji:** Unggah sebagai U-FREE.
  - **Data Uji / Input:** F-DOCX-2501
  - **Hasil yang Diharapkan:** Peringatan "Akun FREE dibatasi 2.500 kata per naskah"; tombol mulai tidak memproses atau ditolak dengan arahan upgrade ke Premium (status 402); saldo tidak berkurang.

- [ ] **UPL-011** - FREE: naskah panjang diarahkan ke Premium
  - **Langkah Uji:** Unggah sebagai U-FREE.
  - **Data Uji / Input:** F-DOCX-6000
  - **Hasil yang Diharapkan:** Ditolak dengan pesan upgrade; ada jalan menuju `/billing`.

- [ ] **UPL-012** - PREMIUM: Token Cap 5
  - **Langkah Uji:** Unggah sebagai U-PREM (saldo >= 20), mulai periksa.
  - **Data Uji / Input:** F-PDF-15000
  - **Hasil yang Diharapkan:** Biaya 5 token (bukan 6 atau lebih); saldo turun tepat 5.

- [ ] **UPL-013** - PREMIUM: biaya 3 token
  - **Langkah Uji:** Catat saldo, mulai periksa, bandingkan saldo.
  - **Data Uji / Input:** F-DOCX-6000, saldo awal 20
  - **Hasil yang Diharapkan:** Saldo menjadi 17; riwayat token mencatat debit audit.

- [ ] **UPL-014** - Saldo tidak cukup
  - **Langkah Uji:** Gunakan akun bersaldo 0 atau kurang dari biaya, mulai periksa.
  - **Data Uji / Input:** Akun saldo 0; F-DOCX-S
  - **Hasil yang Diharapkan:** Ditolak dengan pesan saldo kurang dan tautan ke `/billing`; tidak ada tugas antrean terbentuk.

- [ ] **UPL-015** - Pilihan kedalaman audit
  - **Langkah Uji:** Pilih "Audit penuh", lalu ulangi dengan "Pindai cepat".
  - **Data Uji / Input:** F-DOCX-S, dua kali
  - **Hasil yang Diharapkan:** Audit penuh mencakup kecocokan kata, makna, pola AI, dan pencarian web; pindai cepat hanya kata dan pola dasar tanpa web, dan lebih singkat.

- [ ] **UPL-016** - Antrean dan progres
  - **Langkah Uji:** Mulai periksa lalu amati dashboard dan `/riwayat`.
  - **Data Uji / Input:** F-DOCX-S
  - **Hasil yang Diharapkan:** Tugas muncul di Audit Aktif dengan status menunggu/memproses dan progres naik; pembaruan berkala tanpa muat ulang; selesai otomatis menampilkan tautan ke hasil.

- [ ] **UPL-017** - Progres bertahan saat muat ulang
  - **Langkah Uji:** Saat tugas berjalan, muat ulang halaman.
  - **Data Uji / Input:** Tugas berjalan
  - **Hasil yang Diharapkan:** Progres dan status tetap tampil sesuai kondisi sebenarnya.

- [ ] **UPL-018** - Batalkan audit saat antre
  - **Langkah Uji:** Mulai audit, klik batalkan sebelum selesai.
  - **Data Uji / Input:** Tugas berstatus berjalan
  - **Hasil yang Diharapkan:** Status menjadi dibatalkan; token dikembalikan sesuai kebijakan (kredit refund tercatat); tidak ada laporan.

- [ ] **UPL-019** - Kegagalan pemrosesan dan pengembalian token
  - **Langkah Uji:** Matikan worker atau gunakan berkas yang memicu galat mesin, lalu perhatikan hasil.
  - **Data Uji / Input:** Kondisi galat terkontrol
  - **Hasil yang Diharapkan:** Status gagal dengan pesan jelas; token dikembalikan (refund); pengguna dapat mengulang.

- [ ] **UPL-020** - Dua audit bersamaan
  - **Langkah Uji:** Mulai dua audit berurutan dengan cepat.
  - **Data Uji / Input:** Dua naskah berbeda, saldo cukup
  - **Hasil yang Diharapkan:** Keduanya masuk antrean; saldo terpotong sesuai biaya masing-masing, tanpa potong ganda.

- [ ] **UPL-021** - Klik ganda tombol Mulai periksa
  - **Langkah Uji:** Klik cepat dua kali.
  - **Data Uji / Input:** F-DOCX-S
  - **Hasil yang Diharapkan:** Hanya satu tugas dan satu potongan token (tombol dinonaktifkan saat mengunggah).

---

## 4. Hasil Audit dan Laporan Interaktif (`/audits/:id`)

### 4.1 Skor dan heatmap

- [ ] **RPT-001** - Skor komposit dan rinciannya
  - **Langkah Uji:** Buka hasil audit selesai.
  - **Data Uji / Input:** Audit dari F-PLAG
  - **Hasil yang Diharapkan:** Skor total tampil bersama rincian "Kata sama" (leksikal), "Makna sama" (semantik), "Pola tulisan AI" (stilometri). Skor total mendekati `0,50*L + 0,35*S + 0,15*Stilometri` dari tiga rincian.

- [ ] **RPT-002** - Naskah bersih
  - **Langkah Uji:** Audit naskah orisinal.
  - **Data Uji / Input:** Naskah tulisan sendiri tanpa kutipan
  - **Hasil yang Diharapkan:** Skor rendah; sebagian besar kalimat tanpa penanda.

- [ ] **RPT-003** - Heatmap warna kalimat
  - **Langkah Uji:** Telusuri naskah pada panel heatmap.
  - **Data Uji / Input:** F-PLAG
  - **Hasil yang Diharapkan:** Merah untuk kecocokan kata >= 80%; Oranye untuk makna >= 75%; Kuning untuk anomali pola AI; tanpa warna untuk kalimat bersih. Ada legenda warna yang menerangkan arti.

- [ ] **RPT-004** - Klik kalimat membuka detail
  - **Langkah Uji:** Klik kalimat merah, lalu oranye, lalu kuning.
  - **Data Uji / Input:** Kalimat berwarna dari RPT-003
  - **Hasil yang Diharapkan:** Panel detail ("Detail dan Tulis ulang") terbuka dengan alasan penandaan; dapat ditutup dengan tombol Tutup dan tombol Esc, serta klik latar; fokus kembali wajar.

- [ ] **RPT-005** - Tautan dalam ke kalimat tertentu
  - **Langkah Uji:** Buka URL audit dengan parameter kalimat dari tautan yang disalin (deep link).
  - **Data Uji / Input:** Tautan kalimat dari RPT-004
  - **Hasil yang Diharapkan:** Halaman menggulir ke kalimat tersebut dan menyorotnya.

- [ ] **RPT-006** - Audit mode pindai cepat
  - **Langkah Uji:** Buka hasil dari mode pindai cepat.
  - **Data Uji / Input:** Audit TIER1_ONLY
  - **Hasil yang Diharapkan:** Tidak ada penanda semantik atau web; ada catatan cakupan (coverage notice) yang menjelaskan bagian yang tidak dijalankan.

- [ ] **RPT-007** - Akses laporan milik orang lain
  - **Langkah Uji:** Login U-FREE lain, buka URL audit milik pengguna berbeda.
  - **Data Uji / Input:** ID audit milik akun lain
  - **Hasil yang Diharapkan:** Ditolak atau 404; tidak ada data bocor.

- [ ] **RPT-008** - ID audit tidak valid
  - **Langkah Uji:** Buka `/audits/ngawur`.
  - **Data Uji / Input:** ID acak
  - **Hasil yang Diharapkan:** Pesan tidak ditemukan yang ramah, tidak ada layar kosong atau galat mentah.

### 4.2 Panel Sumber Pembanding dan Modal Preview

- [ ] **SRC-001** - Daftar sumber pembanding
  - **Langkah Uji:** Buka panel Sumber pada audit F-PLAG.
  - **Data Uji / Input:** Audit F-PLAG
  - **Hasil yang Diharapkan:** Daftar sumber (korpus/web) dengan persentase kecocokan dan jenis sumber; urut sesuai kecocokan.

- [ ] **SRC-002** - Buka modal preview sumber
  - **Langkah Uji:** Klik sumber untuk membuka Modal Preview.
  - **Data Uji / Input:** Satu sumber dari daftar
  - **Hasil yang Diharapkan:** Modal menampilkan cuplikan teks sumber dengan bagian yang cocok disorot, berdampingan dengan kalimat naskah; dapat ditutup dengan Esc dan tombol tutup.

- [ ] **SRC-003** - Tautan sumber web aman
  - **Langkah Uji:** Klik tautan sumber web.
  - **Data Uji / Input:** Sumber berjenis web
  - **Hasil yang Diharapkan:** Terbuka di tab baru; hanya tautan `http/https` yang aktif; tidak ada tautan `javascript:` atau alamat internal.

- [ ] **SRC-004** - Sumber tidak tersedia
  - **Langkah Uji:** Buka preview sumber yang telah dihapus atau tidak dapat dijangkau.
  - **Data Uji / Input:** Sumber tak tersedia
  - **Hasil yang Diharapkan:** Pesan sumber tidak dapat ditampilkan; halaman tidak rusak.

- [ ] **SRC-005** - Naskah tanpa sumber
  - **Langkah Uji:** Buka panel Sumber pada audit bersih.
  - **Data Uji / Input:** Audit RPT-002
  - **Hasil yang Diharapkan:** Keadaan kosong "tidak ada sumber pembanding".

### 4.3 Parafrase In-Place

- [ ] **PAR-001** - Menghasilkan 3 variasi
  - **Langkah Uji:** Pilih kalimat berwarna, klik tombol tulis ulang.
  - **Data Uji / Input:** U-PREM, kalimat merah
  - **Hasil yang Diharapkan:** Tampil 3 variasi berbeda dengan makna setara; masing-masing dapat dipilih.

- [ ] **PAR-002** - Terapkan variasi ke naskah
  - **Langkah Uji:** Pilih satu variasi, klik terapkan.
  - **Data Uji / Input:** Variasi dari PAR-001
  - **Hasil yang Diharapkan:** Kalimat pada naskah berganti dan berstatus hijau (RESOLVED_GREEN); kalimat lain tidak berubah.

- [ ] **PAR-003** - Skor diperbarui setelah penerapan
  - **Langkah Uji:** Bandingkan skor komposit sebelum dan sesudah PAR-002.
  - **Data Uji / Input:** Skor sebelum dan sesudah
  - **Hasil yang Diharapkan:** Skor turun atau tetap (tidak naik karena penerapan); rincian dan heatmap ikut diperbarui tanpa muat ulang manual, serta bertahan setelah muat ulang halaman.

- [ ] **PAR-004** - Parafrase periksa ulang
  - **Langkah Uji:** Terapkan variasi yang masih mirip sumber (kemungkinan tetap berwarna).
  - **Data Uji / Input:** Kalimat dengan kecocokan sangat tinggi
  - **Hasil yang Diharapkan:** Hasil diperiksa ulang; bila masih mirip, kalimat tidak otomatis hijau dan pengguna diberi tahu.

- [ ] **PAR-005** - Kuota trial FREE berkurang
  - **Langkah Uji:** Sebagai U-FREE (trial 3), jalankan satu parafrase; lihat tombol dan profil.
  - **Data Uji / Input:** U-FREE, trial 3
  - **Hasil yang Diharapkan:** Tombol menampilkan sisa "(2x trial)" setelah satu pemakaian; nilai di Akun ikut turun.

- [ ] **PAR-006** - Kuota trial habis
  - **Langkah Uji:** Habiskan 3 trial lalu coba lagi.
  - **Data Uji / Input:** U-FREE, trial 0
  - **Hasil yang Diharapkan:** Tombol berubah menjadi "Aktifkan Premium untuk Tulis Ulang"; klik mengarah ke `/billing`; tidak ada variasi dihasilkan.

- [ ] **PAR-007** - PREMIUM: biaya parafrase
  - **Langkah Uji:** Setelah trial habis, jalankan parafrase sebagai U-PREM dan amati saldo.
  - **Data Uji / Input:** U-PREM, trial 0
  - **Hasil yang Diharapkan:** 1 token memberi jatah 10 interaksi (`ai_chat_allowance_remaining`); token baru dipotong hanya saat jatah habis; setiap potongan tercatat di riwayat.

- [ ] **PAR-008** - Parafrase halaman penuh (batch)
  - **Langkah Uji:** Jalankan mode halaman penuh bila tersedia di panel.
  - **Data Uji / Input:** U-PREM, satu halaman (sekitar 1.800 karakter)
  - **Hasil yang Diharapkan:** Satu halaman penuh setara 5 dari 10 interaksi per token (1 token per 2 halaman); saldo/jatah sesuai.

- [ ] **PAR-009** - Layanan AI tidak tersedia
  - **Langkah Uji:** Nonaktifkan kunci Gemini dan 9Router, jalankan parafrase.
  - **Data Uji / Input:** Mesin AI mati
  - **Hasil yang Diharapkan:** Pesan galat jelas (layanan sementara tidak tersedia, kode AI_001), bukan jawaban tiruan; kuota trial dan token tidak terpotong.

- [ ] **PAR-010** - Klik ganda tombol tulis ulang
  - **Langkah Uji:** Klik cepat dua kali.
  - **Data Uji / Input:** U-FREE, trial 3
  - **Hasil yang Diharapkan:** Hanya satu pemanggilan dan satu pengurangan kuota ("Menulis ulang..." menonaktifkan tombol).

- [ ] **PAR-011** - Parafrase tanpa memilih kalimat
  - **Langkah Uji:** Buka panel tanpa kalimat terpilih.
  - **Data Uji / Input:** Tanpa pilihan
  - **Hasil yang Diharapkan:** Tombol nonaktif.

---

## 5. Sertifikat, Ekspor, dan Verifikasi Publik

### 5.1 Unduh dokumen

- [ ] **EXP-001** - FREE tidak dapat mengunduh PDF resmi
  - **Langkah Uji:** Buka hasil audit sebagai U-FREE.
  - **Data Uji / Input:** U-FREE
  - **Hasil yang Diharapkan:** Tombol "Unduh Dokumen (Premium)" tampil; klik mengarah ke `/billing`; tidak ada berkas terunduh. Akses langsung ke URL ekspor ditolak.

- [ ] **EXP-002** - PREMIUM mengunduh Sertifikat Audit (PDF)
  - **Langkah Uji:** Klik Unduh -> Sertifikat Audit (PDF).
  - **Data Uji / Input:** U-PREM, audit selesai
  - **Hasil yang Diharapkan:** PDF terunduh dengan nama berkas wajar; memuat identitas dokumen, skor, tanggal, dan QR Code.

- [ ] **EXP-003** - Isi sertifikat benar
  - **Langkah Uji:** Buka PDF sertifikat.
  - **Data Uji / Input:** PDF dari EXP-002
  - **Hasil yang Diharapkan:** Skor, rincian, dan penafian sesuai laporan; catatan cakupan muncul bila mode pindai cepat; tipografi terbaca, tidak ada teks terpotong.

- [ ] **EXP-004** - QR Code mengarah ke verifikasi
  - **Langkah Uji:** Pindai QR dengan ponsel.
  - **Data Uji / Input:** QR pada PDF
  - **Hasil yang Diharapkan:** Membuka `/verify/<certificate_uuid>` dan menampilkan detail yang cocok.

- [ ] **EXP-005** - Ekspor Naskah Revisi (DOCX)
  - **Langkah Uji:** Terapkan minimal satu parafrase, lalu Unduh -> Naskah Revisi (DOCX).
  - **Data Uji / Input:** Audit dengan 1+ kalimat hijau
  - **Hasil yang Diharapkan:** DOCX terbuka di Word; kalimat hasil parafrase menggantikan kalimat asli; format paragraf tidak rusak.

- [ ] **EXP-006** - Ekspor Naskah Revisi (PDF beranotasi)
  - **Langkah Uji:** Unduh -> Naskah Revisi (PDF).
  - **Data Uji / Input:** Audit F-PLAG
  - **Hasil yang Diharapkan:** PDF berisi naskah dengan sorotan warna sesuai tag; dapat dibaca.

- [ ] **EXP-007** - Ekspor tanpa perubahan
  - **Langkah Uji:** Ekspor naskah revisi tanpa menerapkan parafrase.
  - **Data Uji / Input:** Audit tanpa kalimat hijau
  - **Hasil yang Diharapkan:** Berkas tetap terbentuk (naskah apa adanya) atau pesan jelas bila tidak ada perubahan; tidak ada galat mentah.

- [ ] **EXP-008** - Indikator sibuk saat menyiapkan unduhan
  - **Langkah Uji:** Klik Unduh lalu amati tombol.
  - **Data Uji / Input:** U-PREM
  - **Hasil yang Diharapkan:** Tombol berlabel "Menyiapkan..." dan nonaktif sampai selesai; menu tertutup dengan Esc.

- [ ] **EXP-009** - Akses ekspor milik orang lain
  - **Langkah Uji:** Akses URL ekspor milik laporan pengguna lain.
  - **Data Uji / Input:** ID laporan akun lain
  - **Hasil yang Diharapkan:** Ditolak (403/404).

### 5.2 Verifikasi publik

- [ ] **VER-001** - Verifikasi sertifikat valid
  - **Langkah Uji:** Buka `/verify/<uuid>` tanpa login.
  - **Data Uji / Input:** UUID dari sertifikat PREMIUM
  - **Hasil yang Diharapkan:** Tampil status sah, detail sertifikat (tanggal, skor, ringkasan) tanpa membuka isi naskah atau data pribadi berlebihan.

- [ ] **VER-002** - Verifikasi lewat kotak pencarian
  - **Langkah Uji:** Buka `/verify`, tempel UUID, klik verifikasi.
  - **Data Uji / Input:** UUID sertifikat
  - **Hasil yang Diharapkan:** Hasil sama dengan VER-001.

- [ ] **VER-003** - UUID tidak ditemukan
  - **Langkah Uji:** Verifikasi UUID acak berformat benar.
  - **Data Uji / Input:** `00000000-0000-4000-8000-000000000000`
  - **Hasil yang Diharapkan:** Pesan tidak ditemukan/tidak sah yang jelas.

- [ ] **VER-004** - Format UUID salah
  - **Langkah Uji:** Verifikasi teks bebas.
  - **Data Uji / Input:** `abc`; `<script>alert(1)</script>`
  - **Hasil yang Diharapkan:** Pesan format tidak valid; tidak ada eksekusi skrip.

- [ ] **VER-005** - Sertifikat milik akun yang telah dihapus
  - **Langkah Uji:** Hapus akun pemilik (lihat ACC-014), lalu verifikasi UUID lamanya.
  - **Data Uji / Input:** UUID dari akun terhapus
  - **Hasil yang Diharapkan:** Tidak ditemukan (data ikut dihapus); tidak ada kebocoran data.

- [ ] **VER-006** - Verifikasi invoice publik
  - **Langkah Uji:** Pindai QR pada PDF invoice atau buka tautan verifikasi invoice memakai `order_id`.
  - **Data Uji / Input:** `order_id` invoice sukses
  - **Hasil yang Diharapkan:** Menampilkan keabsahan, nominal, paket, dan tanggal tanpa data sensitif (tanpa email penuh).

- [ ] **VER-007** - Verifikasi invoice tidak valid
  - **Langkah Uji:** Gunakan `order_id` acak.
  - **Data Uji / Input:** `ORDER-NGAWUR-1`
  - **Hasil yang Diharapkan:** Tidak ditemukan.

---

## 6. Billing dan Pembelian Token

- [ ] **BIL-001** - Tampilan saldo dan panduan
  - **Langkah Uji:** Buka `/billing`.
  - **Data Uji / Input:** U-FREE
  - **Hasil yang Diharapkan:** Saldo token benar; pilihan satuan dan tiga paket tampil dengan harga tepat; panduan biaya token sesuai aturan bagian 0.4.

- [ ] **BIL-002** - Harga paket bundling
  - **Langkah Uji:** Periksa kartu paket.
  - **Data Uji / Input:** Starter, Skripsi Pro, Riset Intensif
  - **Hasil yang Diharapkan:** Starter 15 token Rp 25.000; Skripsi Pro 50 token Rp 65.000; Riset Intensif 150 token Rp 150.000.

- [ ] **BIL-003** - Beli token satuan minimal
  - **Langkah Uji:** Isi jumlah 5, lanjut ke konfirmasi.
  - **Data Uji / Input:** 5 token
  - **Hasil yang Diharapkan:** Total Rp 10.000; konfirmasi menampilkan rincian; Snap terbuka.

- [ ] **BIL-004** - Batas jumlah token satuan
  - **Langkah Uji:** Isi jumlah di luar rentang.
  - **Data Uji / Input:** 0; 4; 501; -3; `abc`; 7,5
  - **Hasil yang Diharapkan:** Ditolak (rentang 5 sampai 500, bilangan bulat); tidak ada transaksi.

- [ ] **BIL-005** - Hitung total satuan
  - **Langkah Uji:** Ubah jumlah dan amati total.
  - **Data Uji / Input:** 5; 17; 100; 500
  - **Hasil yang Diharapkan:** Rp 10.000; Rp 34.000; Rp 200.000; Rp 1.000.000.

- [ ] **BIL-006** - Pembayaran sukses (Sandbox)
  - **Langkah Uji:** Pilih paket Starter, selesaikan pembayaran di Snap dengan metode uji sukses.
  - **Data Uji / Input:** Starter; kartu/VA sandbox sukses
  - **Hasil yang Diharapkan:** Webhook `settlement`/`capture` memproses; saldo bertambah 15; peran FREE berubah menjadi PREMIUM; invoice berstatus sukses di riwayat; menu dan tombol unduh ikut berubah.

- [ ] **BIL-007** - Pembayaran tertunda
  - **Langkah Uji:** Buat transaksi lalu jangan bayar.
  - **Data Uji / Input:** VA yang belum dibayar
  - **Hasil yang Diharapkan:** Invoice berstatus pending; saldo dan peran tidak berubah.

- [ ] **BIL-008** - Pembayaran gagal, ditolak, atau kedaluwarsa
  - **Langkah Uji:** Gunakan metode sandbox ditolak atau biarkan kedaluwarsa.
  - **Data Uji / Input:** Kartu ditolak
  - **Hasil yang Diharapkan:** Invoice gagal/kedaluwarsa; saldo tidak berubah.

- [ ] **BIL-009** - Tutup jendela Snap tanpa membayar
  - **Langkah Uji:** Buka Snap lalu tutup.
  - **Data Uji / Input:** Tutup jendela
  - **Hasil yang Diharapkan:** Kembali ke halaman billing dengan pesan netral; tidak ada saldo baru.

- [ ] **BIL-010** - Webhook ganda (idempoten)
  - **Langkah Uji:** Kirim ulang notifikasi `settlement` yang sama.
  - **Data Uji / Input:** Notifikasi duplikat
  - **Hasil yang Diharapkan:** Saldo hanya bertambah sekali.

- [ ] **BIL-011** - Webhook dengan tanda tangan palsu
  - **Langkah Uji:** Kirim webhook dengan SHA-512 yang salah.
  - **Data Uji / Input:** `signature_key` salah
  - **Hasil yang Diharapkan:** Ditolak; saldo dan peran tidak berubah.

- [ ] **BIL-012** - Riwayat Invoice
  - **Langkah Uji:** Lihat daftar invoice.
  - **Data Uji / Input:** U-PREM dengan beberapa transaksi
  - **Hasil yang Diharapkan:** Daftar memuat nomor pesanan, paket, nominal, status, dan tanggal; hanya milik sendiri.

- [ ] **BIL-013** - Unduh PDF invoice
  - **Langkah Uji:** Klik unduh pada invoice sukses.
  - **Data Uji / Input:** Invoice berstatus sukses
  - **Hasil yang Diharapkan:** PDF terunduh dengan rincian benar dan QR verifikasi invoice (uji pemindaian di VER-006).

- [ ] **BIL-014** - Unduh PDF invoice yang belum dibayar
  - **Langkah Uji:** Coba unduh invoice pending/gagal.
  - **Data Uji / Input:** Invoice pending
  - **Hasil yang Diharapkan:** Ditolak (403) atau tombol tidak tersedia.

- [ ] **BIL-015** - Pembelian saat berstatus PREMIUM
  - **Langkah Uji:** Beli paket kedua sebagai U-PREM.
  - **Data Uji / Input:** U-PREM, Skripsi Pro
  - **Hasil yang Diharapkan:** Saldo bertambah 50; tetap PREMIUM.

- [ ] **BIL-016** - Akses invoice orang lain
  - **Langkah Uji:** Buka URL PDF invoice milik akun lain.
  - **Data Uji / Input:** ID invoice akun lain
  - **Hasil yang Diharapkan:** Ditolak (403/404).

---

## 7. Riwayat

- [ ] **HIS-001** - Daftar riwayat
  - **Langkah Uji:** Buka `/riwayat`.
  - **Data Uji / Input:** Akun dengan 10+ audit
  - **Hasil yang Diharapkan:** Daftar terurut terbaru, memuat nama berkas, tanggal, skor, status.

- [ ] **HIS-002** - Filter dan pencarian
  - **Langkah Uji:** Gunakan filter status dan pencarian nama berkas.
  - **Data Uji / Input:** Status selesai; kata kunci sebagian nama
  - **Hasil yang Diharapkan:** Daftar tersaring benar; keadaan kosong tampil bila tidak ada hasil.

- [ ] **HIS-003** - Buka hasil dari riwayat
  - **Langkah Uji:** Klik baris audit selesai.
  - **Data Uji / Input:** Satu baris
  - **Hasil yang Diharapkan:** Membuka `/audits/:id` yang sesuai.

- [ ] **HIS-004** - Ekspor CSV riwayat
  - **Langkah Uji:** Klik ekspor CSV bila tersedia.
  - **Data Uji / Input:** Riwayat berisi nama berkas dengan koma/tanda kutip
  - **Hasil yang Diharapkan:** CSV terunduh, terbuka benar di spreadsheet, tidak ada injeksi rumus (sel dimulai `=`, `+`, `-`, `@` dinetralkan).

- [ ] **HIS-005** - Halaman berikutnya
  - **Langkah Uji:** Telusuri paginasi.
  - **Data Uji / Input:** Lebih dari satu halaman
  - **Hasil yang Diharapkan:** Data tidak duplikat atau hilang antarhalaman.

- [ ] **HIS-006** - Hapus naskah dari riwayat
  - **Langkah Uji:** Hapus satu naskah dan konfirmasi.
  - **Data Uji / Input:** Satu naskah dengan audit dan parafrase
  - **Hasil yang Diharapkan:** Naskah, audit, kalimat, laporan, dan sesi terkait hilang dari riwayat; URL `/audits/:id` lama menjadi tidak ditemukan; berkas fisik terhapus (cek disk/DB).

---

## 8. Manajemen Akun (`/akun`)

- [ ] **ACC-001** - Tampilan profil dan status paket
  - **Langkah Uji:** Buka `/akun`.
  - **Data Uji / Input:** U-FREE
  - **Hasil yang Diharapkan:** Nama, email, peran, saldo, sisa trial benar; kartu status paket sesuai peran.

- [ ] **ACC-002** - Ubah nama profil
  - **Langkah Uji:** Ubah nama dan simpan.
  - **Data Uji / Input:** Nama `Budi S. Pratama`
  - **Hasil yang Diharapkan:** Berhasil; nama baru tampil di Navbar tanpa muat ulang.

- [ ] **ACC-003** - Nama tidak valid
  - **Langkah Uji:** Simpan nama kosong, 1 karakter, atau lebih dari 255 karakter.
  - **Data Uji / Input:** ``; `A`; 256 karakter
  - **Hasil yang Diharapkan:** Ditolak dengan pesan validasi; nama lama tetap.

- [ ] **ACC-004** - Nama berisi HTML
  - **Langkah Uji:** Simpan nama berisi tag.
  - **Data Uji / Input:** `<img src=x onerror=alert(1)>`
  - **Hasil yang Diharapkan:** Ditampilkan sebagai teks biasa atau ditolak; tidak ada skrip berjalan di Navbar, Akun, maupun admin.

- [ ] **ACC-005** - Ubah kata sandi sukses
  - **Langkah Uji:** Isi sandi lama dan baru, simpan, logout, login ulang.
  - **Data Uji / Input:** Lama `Rahasia123`; baru `Baru12345`
  - **Hasil yang Diharapkan:** Berhasil; login dengan sandi baru sukses dan sandi lama ditolak.

- [ ] **ACC-006** - Sandi lama salah
  - **Langkah Uji:** Isi sandi lama yang keliru.
  - **Data Uji / Input:** Sandi lama `SalahTotal1`
  - **Hasil yang Diharapkan:** Ditolak dengan pesan sandi lama salah.

- [ ] **ACC-007** - Sandi baru lemah atau sama
  - **Langkah Uji:** Isi sandi baru kurang dari 8 karakter; lalu sama dengan sandi lama.
  - **Data Uji / Input:** `Ab1`; sandi baru = sandi lama
  - **Hasil yang Diharapkan:** Keduanya ditolak dengan pesan jelas.

- [ ] **ACC-008** - Akun Google tanpa sandi
  - **Langkah Uji:** Buka kartu sandi pada U-GOOGLE.
  - **Data Uji / Input:** U-GOOGLE
  - **Hasil yang Diharapkan:** Perilaku wajar (tanpa kolom sandi lama atau ada petunjuk membuat sandi); tidak ada galat mentah.

- [ ] **ACC-009** - Logout biasa
  - **Langkah Uji:** Klik keluar, lalu tekan tombol kembali browser.
  - **Data Uji / Input:** Sesi aktif
  - **Hasil yang Diharapkan:** Kembali ke beranda tamu; halaman terproteksi tidak dapat dibuka lagi; data pengguna tidak tersisa di layar.

- [ ] **ACC-010** - Logout semua perangkat
  - **Langkah Uji:** Login di dua browser (A dan B), di A klik "Logout semua perangkat", lalu lakukan aksi di B.
  - **Data Uji / Input:** U-FREE di dua browser
  - **Hasil yang Diharapkan:** Sesi B tidak berlaku lagi (permintaan berikut mengalihkan ke login); sesi A juga berakhir.

- [ ] **ACC-011** - Ubah sandi mencabut sesi lain
  - **Langkah Uji:** Login di A dan B, ganti sandi di A, lakukan aksi di B.
  - **Data Uji / Input:** U-FREE di dua browser
  - **Hasil yang Diharapkan:** Sesi B tidak berlaku lagi setelah token kedaluwarsa atau pada permintaan berikutnya.

- [ ] **ACC-012** - Dialog hapus akun: konfirmasi wajib
  - **Langkah Uji:** Klik "Hapus akun saya", biarkan kolom konfirmasi kosong atau salah, coba lanjut.
  - **Data Uji / Input:** `hapus saja`; kosong
  - **Hasil yang Diharapkan:** Tombol hapus akhir nonaktif sampai mengetik `HAPUS` (tidak peka huruf besar-kecil); tombol Batal menutup dialog tanpa efek.

- [ ] **ACC-013** - Hapus akun dengan sandi salah
  - **Langkah Uji:** Ketik `HAPUS`, isi sandi salah, lanjut.
  - **Data Uji / Input:** `HAPUS` + sandi salah
  - **Hasil yang Diharapkan:** Ditolak dengan pesan galat; akun tetap ada dan dapat dipakai login.

- [ ] **ACC-014** - Hapus akun berhasil dan Hard-Delete Cascade (UU PDP)
  - **Langkah Uji:** Siapkan akun dengan naskah, audit, laporan, dan riwayat parafrase; ketik `HAPUS`, isi sandi benar, konfirmasi. Setelah itu cek basis data dan disk.
  - **Data Uji / Input:** Akun dengan 2 naskah dan 1 laporan; `HAPUS` + sandi benar
  - **Hasil yang Diharapkan:** Pengguna keluar dan dialihkan ke `/` dengan notifikasi "Akun dan seluruh naskah Anda sudah dihapus." Baris pada `documents`, `audit_tasks`, `audit_sentences`, `audit_reports`, `chat_sessions`, `chat_messages` milik akun terhapus; berkas fisik naskah hilang dari disk; login lama gagal; UUID sertifikat lama tidak dapat diverifikasi; tidak ada data naskah masuk `corpus_documents`.

- [ ] **ACC-015** - Hapus akun Google (tanpa sandi)
  - **Langkah Uji:** Pada U-GOOGLE, ketik `HAPUS`, kosongkan sandi, konfirmasi.
  - **Data Uji / Input:** U-GOOGLE
  - **Hasil yang Diharapkan:** Berhasil sesuai kebijakan akun tanpa sandi; data terhapus penuh seperti ACC-014.

- [ ] **ACC-016** - Pendaftaran ulang setelah akun dihapus
  - **Langkah Uji:** Daftar dengan email akun yang sudah dihapus.
  - **Data Uji / Input:** Email dari ACC-014
  - **Hasil yang Diharapkan:** Dianggap akun baru dengan 5 token dan trial 3; tidak ada data lama pulih.

- [ ] **ACC-017** - Tidak ada penyimpanan otomatis ke korpus
  - **Langkah Uji:** Setelah beberapa audit selesai, periksa tabel `corpus_documents`.
  - **Data Uji / Input:** Basis data
  - **Hasil yang Diharapkan:** Jumlah baris tidak bertambah akibat naskah pengguna (Zero Auto-Ingestion).

---

## 9. Panel Admin Read-Only

Seluruh halaman admin hanya memantau. Tidak boleh ada tombol suspend, ubah saldo, unggah ZIP, atau pengatur bobot algoritma.

- [ ] **ADM-001** - Ringkasan admin
  - **Langkah Uji:** Login U-ADMIN, buka `/admin`.
  - **Data Uji / Input:** U-ADMIN
  - **Hasil yang Diharapkan:** Kartu analitik (pengguna, audit, pendapatan), distribusi peran, dan grafik tren tampil; angka konsisten dengan basis data.

- [ ] **ADM-002** - Daftar pengguna
  - **Langkah Uji:** Buka `/admin/pengguna`; cari dan paginasi.
  - **Data Uji / Input:** Kata kunci email
  - **Hasil yang Diharapkan:** Daftar pengguna (peran, status, saldo, kunci akun) hanya baca; pencarian dan paginasi berfungsi.

- [ ] **ADM-003** - Tidak ada aksi mutasi pengguna
  - **Langkah Uji:** Periksa seluruh baris dan menu pada halaman pengguna.
  - **Data Uji / Input:** Halaman `/admin/pengguna`
  - **Hasil yang Diharapkan:** Tidak ada tombol suspend/aktifkan, ubah peran, atau ubah saldo.

- [ ] **ADM-004** - Daftar transaksi
  - **Langkah Uji:** Buka `/admin/transaksi`.
  - **Data Uji / Input:** Beberapa transaksi dari BIL
  - **Hasil yang Diharapkan:** Log transaksi dan ringkasan invoice sesuai data; hanya baca.

- [ ] **ADM-005** - Log aktivitas
  - **Langkah Uji:** Buka `/admin/aktivitas`; telusuri halaman.
  - **Data Uji / Input:** Setelah menjalankan aksi login, audit, dan pembayaran
  - **Hasil yang Diharapkan:** Entri audit log muncul dengan hasil SUCCESS/FAILURE/BLOCKED; tidak ada sandi atau token tampil.

- [ ] **ADM-006** - Kesehatan sistem
  - **Langkah Uji:** Buka `/admin/sistem`.
  - **Data Uji / Input:** Semua layanan hidup, lalu matikan Redis
  - **Hasil yang Diharapkan:** Panel menunjukkan status basis data, Redis, worker, dan mesin AI; saat Redis mati, indikator berubah ke status bermasalah tanpa merusak halaman.

- [ ] **ADM-007** - Hanya metode GET
  - **Langkah Uji:** Dari U-ADMIN, kirim `POST/PUT/PATCH/DELETE` ke endpoint `/api/v1/admin/*` lewat alat uji API.
  - **Data Uji / Input:** Token ADMIN, metode non-GET
  - **Hasil yang Diharapkan:** Ditolak (405/404/403); tidak ada perubahan data.

- [ ] **ADM-008** - Admin tidak dapat memakai fitur pengguna
  - **Langkah Uji:** Dari U-ADMIN, panggil endpoint unggah, audit, atau topup lewat alat API.
  - **Data Uji / Input:** Token ADMIN
  - **Hasil yang Diharapkan:** Ditolak sesuai kebijakan peran.

- [ ] **ADM-009** - Pengguna bukan admin mengakses API admin
  - **Langkah Uji:** Dengan token U-FREE, panggil `GET /api/v1/admin/analytics`.
  - **Data Uji / Input:** Token FREE
  - **Hasil yang Diharapkan:** 403; tidak ada data.

- [ ] **ADM-010** - Data pribadi pada tampilan admin
  - **Langkah Uji:** Periksa halaman admin untuk data sensitif.
  - **Data Uji / Input:** Halaman pengguna dan aktivitas
  - **Hasil yang Diharapkan:** Tidak ada isi naskah, hash sandi, atau token tampil.

---

## 10. Lintas Fitur (Non-Fungsional dari Sisi Pengguna)

- [ ] **XFT-001** - Zero-Emoji
  - **Langkah Uji:** Telusuri seluruh halaman, pesan galat, notifikasi, PDF, dan email.
  - **Data Uji / Input:** Semua alur
  - **Hasil yang Diharapkan:** Tidak ada karakter emoji pada antarmuka maupun dokumen yang dihasilkan.

- [ ] **XFT-002** - Responsif
  - **Langkah Uji:** Uji lebar 375, 768, 1280 px pada halaman utama tiap bagian.
  - **Data Uji / Input:** Tiga lebar
  - **Hasil yang Diharapkan:** Tidak ada tumpang tindih, teks terpotong, atau gulir horizontal yang tidak disengaja.

- [ ] **XFT-003** - Navigasi keyboard dan fokus
  - **Langkah Uji:** Telusuri form, modal, dan menu hanya dengan Tab, Shift+Tab, Enter, Esc.
  - **Data Uji / Input:** Form login, modal parafrase, menu Unduh, dialog hapus akun
  - **Hasil yang Diharapkan:** Urutan fokus logis, indikator fokus terlihat, Esc menutup modal.

- [ ] **XFT-004** - Ketahanan galat jaringan
  - **Langkah Uji:** Matikan backend saat berada di halaman dan lakukan aksi.
  - **Data Uji / Input:** Backend mati
  - **Hasil yang Diharapkan:** Notifikasi galat yang dapat dipahami; tidak ada layar putih atau spinner tak berujung.

- [ ] **XFT-005** - Kedaluwarsa token akses
  - **Langkah Uji:** Tunggu token akses (15 menit) habis lalu lakukan aksi.
  - **Data Uji / Input:** Sesi dengan Ingat Sesi aktif
  - **Hasil yang Diharapkan:** Token diperbarui otomatis, aksi berlanjut; bila refresh juga habis, diarahkan ke login dengan pesan.

- [ ] **XFT-006** - Pencegahan XSS pada nama berkas
  - **Langkah Uji:** Unggah berkas bernama berisi tag HTML (nama berkas sah).
  - **Data Uji / Input:** `<b>skripsi</b>.docx`
  - **Hasil yang Diharapkan:** Nama tampil sebagai teks pada riwayat, hasil, dan unduhan; tidak ada HTML dirender.

- [ ] **XFT-007** - Kompatibilitas browser
  - **Langkah Uji:** Ulangi alur inti (AUTH-027, UPL-001, RPT-001, PAR-002, EXP-002) di browser kedua.
  - **Data Uji / Input:** Firefox atau Safari
  - **Hasil yang Diharapkan:** Hasil setara dengan Chrome.

---

## 11. Rekap dan Catatan Cacat

### 11.1 Rekap per bagian
| Bagian | Prefiks | Jumlah Kasus | Lulus | Gagal | Tertunda |
|---|---|---|---|---|---|
| 1 Autentikasi | AUTH | 49 | | | |
| 2 Dashboard dan Navigasi | NAV | 13 | | | |
| 3 Unggah dan Antrean | UPL | 21 | | | |
| 4 Hasil Audit | RPT, SRC, PAR | 24 | | | |
| 5 Sertifikat, Ekspor, Verifikasi | EXP, VER | 16 | | | |
| 6 Billing | BIL | 16 | | | |
| 7 Riwayat | HIS | 6 | | | |
| 8 Manajemen Akun | ACC | 17 | | | |
| 9 Admin Read-Only | ADM | 10 | | | |
| 10 Lintas Fitur | XFT | 7 | | | |
| **Total** | | **179** | | | |

### 11.2 Catatan Cacat
| ID Uji | Hasil Aktual | Tingkat (Kritis/Tinggi/Sedang/Rendah) | Bukti (tangkapan layar/log) | Status |
|---|---|---|---|---|
| | | | | |

### 11.3 Penandatanganan
| Peran | Nama | Tanggal | Tanda Tangan |
|---|---|---|---|
| Penguji | | | |
| Peninjau | | | |
