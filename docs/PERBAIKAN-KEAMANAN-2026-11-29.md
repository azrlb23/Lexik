# Perbaikan Temuan Keamanan dan Integritas, 2026-11-29

Dokumen ini mencatat setiap temuan dari pemindaian ulang mesin pemeriksaan plagiarisme dan chatbot: apa yang diubah, bagaimana caranya, dan bagian mana yang terpengaruh. Pemindaian lanjutan setelah perbaikan ada di bagian 5. Dokumen ini melengkapi `docs/SECURITY_AUDIT_REPORT.md` (audit 2026-11-28).

Hasil verifikasi akhir: `ruff` bersih, 474 tes backend lulus (29 di antaranya baru di `backend/tests/test_hardening_round2.py`), `npm run build` lulus, tes navigasi lulus, `npm audit --omit=dev` 0 kerentanan, tidak ada berkas kode di atas 150 baris, tidak ada emoji.

## 1. Ringkasan status

| ID | Temuan | Status |
|---|---|---|
| A1 | ADMIN diperlakukan seperti PREMIUM pada endpoint yang mengubah data | Diperbaiki |
| A2 | ADMIN bisa membuka isi naskah dan laporan pengguna lain | Diperbaiki |
| A3 | Parafrase satu halaman ditagih 1 token per halaman, seharusnya 1 token per 2 halaman | Diperbaiki |
| A4 | Jalur khusus uji (`DependsParam`) di kode produksi | Diperbaiki (dihapus) |
| B5 | "Pakai" parafrase menerima teks sembarang dan tidak membandingkan dengan sumber | Diperbaiki (validasi server dan periksa ulang terhadap sumber, bagian 6) |
| B6 | Hasil tampak valid saat pemindaian web mati | Diperbaiki |
| B7 | Pindai cepat setara dengan audit penuh pada sertifikat | Diperbaiki (diberi label) |
| B8 | Pembanding internal hampir kosong | Temuan keliru: database berisi 25.961 dokumen; yang rusak adalah pencarian (bagian 6) |
| B9 | Filter evasi hanya Cyrillic dan zero-width | Diperbaiki |
| B10 | "Pakai" parafrase tanpa kunci baris | Diperbaiki |
| C11 | Guardrail chat mudah dilewati dan salah memblokir | Diperbaiki |
| C12 | Riwayat dan pertanyaan tidak dibungkus penanda tak tepercaya | Diperbaiki |
| C13 | Kuota dicek sebelum LLM dipanggil, dipotong sesudahnya | Dimitigasi (satu permintaan AI per pengguna) |
| D14 | Pembatas laju: header IP palsu, tidak ada kunci per akun, fallback memori | Diperbaiki (rute rawan ditolak saat Redis mati di produksi, bagian 6) |
| D15 | Token akses di `localStorage` | Diperbaiki (token hanya di memori halaman, bagian 6) |
| D16 | Halaman verifikasi menampilkan nama lengkap | Diperbaiki (disamarkan) |
| D17 | Webhook Midtrans melewati tanda tangan untuk `payment_notif_test_` | Diperbaiki |
| D18 | Kunci demo Midtrans sebagai nilai bawaan | Dimitigasi (peringatan saat startup) |
| E19 | Halaman Privasi memuat nama tabel teknis dan klaim yang tidak benar | Diperbaiki |
| E20 | Kata "akademik" di prompt AI dan pesan galat | Diperbaiki |
| E21 | Dokumen belum selaras | Diperbaiki (kontrak API dan `AGENTS.md`) |
| E22 | Peringatan hapus naskah belum menyebut sertifikat | Diperbaiki |
| N1 | Token akses tidak dicabut saat logout dan ganti sandi | Diperbaiki (versi token, bagian 6) |
| N2 | Memori pembatas laju bisa tumbuh tanpa batas | Diperbaiki |
| N3 | Penanda pembatas prompt bisa ditutup dari dalam naskah | Diperbaiki |
| N4 | Warna ungu terlarang pada komponen baru di beranda | Diperbaiki |
| N5 | Pendaftaran tanpa verifikasi email | Diperbaiki (bagian 6) |
| N6 | Pencarian sidik jari korpus hanya menemukan 1 dari 12 salinan | Diperbaiki (bagian 6) |
| N7 | Tes mengirim email sungguhan lewat SMTP dari `.env` | Diperbaiki (bagian 6) |

## 2. Rincian per temuan

### A1. ADMIN pada endpoint yang mengubah data
- **Terhadap apa:** `backend/app/api/deps.py` dan endpoint `POST/DELETE` pada dokumen, audit, chat, parafrase, top-up, dan hapus sesi chat. Peran `ADMIN` lolos pengecekan kuota karena dianggap bukan `FREE`.
- **Perubahan:** dependensi baru `get_current_writer` menolak `ADMIN` dengan 403 `ADMIN_READ_ONLY`. Dipasang pada `upload_document`, `delete_document`, `start_audit`, `cancel_audit`, `topup_tokens`, `delete_session`, `send_chat_message`, `paraphrase_sentence`, dan `apply_paraphrase`.
- **Efek:** akun admin benar-benar baca-saja sesuai `AGENTS.md`. Endpoint `/auth/*` milik akunnya sendiri tidak berubah. Frontend tidak terpengaruh karena halaman admin hanya memakai `GET`.
- **Tes:** `test_admin_cannot_use_write_dependency`.

### A2. ADMIN membuka isi naskah pengguna
- **Terhadap apa:** `check_report_authorization` di `backend/app/services/report_view_helper.py`, dipakai oleh `GET /reports/{id}`, `export-pdf`, `export-document`, `preview-pdf`, dan `source-preview`.
- **Perubahan:** pengecekan kini hanya meloloskan pemilik laporan. Bagian admin dihapus. Pengecekan `FREE` untuk unduhan resmi tetap.
- **Efek:** janji pada halaman Privasi ("admin tidak dapat membuka isi naskah") kini benar. Endpoint pemantauan admin (`/admin/*`) tidak membaca isi naskah sehingga tidak terpengaruh. Tes lama yang mengharapkan admin berhasil diubah menjadi mengharapkan 403.
- **Tes:** `test_report_content_is_owner_only_even_for_admin`, serta `test_tc_sec_02` dan `test_tc_sec_38` yang diperbarui.

### A3. Biaya parafrase satu halaman
- **Terhadap apa:** logika kuota di `AssistantService` (`consume_ai_quota` dan `check_ai_quota_available`).
- **Perubahan:** logika dipindahkan ke modul baru `backend/app/services/ai_quota.py` dengan satuan interaksi. Satu Token menghasilkan 10 interaksi. Chat, kalimat, dan paragraf memakai 1 interaksi; `FULL_PAGE` memakai 5 interaksi, jadi 1 Token mencakup 2 halaman. Satu halaman didefinisikan 1.800 karakter (sudah ada di kode sebagai `_CHARS_PER_PAGE`).
- **Efek:** pengguna Premium yang memakai parafrase satu halaman membayar separuh dari sebelumnya, sesuai `AGENTS.md`. Perilaku chat biasa tidak berubah (1 Token menghasilkan 9 sisa interaksi). Transaksi `DEBIT_CHAT_PARAPHRASE` tetap bernilai 1 token setiap kali jatah interaksi habis. Panduan di halaman Token (`TokenGuide`) disesuaikan dan `AGENTS.md` diberi definisi halaman.
- **Tes:** `test_full_page_costs_half_a_token`, `test_consume_quota_premium_allowance_and_full_page` (diperbarui).

### A4. Jalur khusus uji di kode produksi
- **Terhadap apa:** `check_report_authorization` menerima objek `Depends` dan menyimpulkan pemilik dari laporan.
- **Perubahan:** jalur itu dihapus bersama impor `DependsParam`. Tes yang bergantung padanya kini memberi pengguna pemilik secara eksplisit.
- **Efek:** tidak ada perubahan perilaku untuk pengguna; mengurangi permukaan serangan dan membuat tes lebih ketat.

### B5. "Pakai" parafrase menerima teks sembarang
- **Terhadap apa:** `apply_paraphrase_update` di `paraphrase_helper.py`. Sebelumnya hanya membandingkan teks baru dengan kalimat asli: "xxx" tumpang tindih 0% dan menjadikan kalimat `RESOLVED_GREEN`, sehingga skor dan sertifikat bisa dibersihkan.
- **Perubahan:** modul baru `paraphrase_validation.py` menolak teks pengganti yang (a) lebih pendek dari 0,5x atau lebih panjang dari 3x jumlah kata asli, (b) berulang (kata unik di bawah 60%) atau bukan huruf (di bawah 70%), (c) untuk `RED` dan `ORANGE` masih mirip kalimat asli (tumpang tindih 60% atau lebih; sebelumnya 75%), atau (d) masih mirip teks sumber yang cocok pada anotasi laporan (50% atau lebih). Anotasi yang diganti diberi `user_edited: true` (modul `paraphrase_rescore.py`), laporan dan sertifikat mencatat jumlah kalimat yang diganti, dan `CoverageNotice` menampilkannya di antarmuka.
- **Efek:** teks asal-asalan, salinan tipis dari sumber, dan penggantian pendek ditolak 400 (`PARAPHRASE_INVALID` atau `PARAPHRASE_TOO_SIMILAR`). Antarmuka "Pakai" sudah menampilkan galat 400 yang ada. Pengguna Premium yang menulis ulang dengan baik tidak terpengaruh.
- **Catatan:** pada putaran pertama ini hanya validasi bentuk; pemeriksaan ulang terhadap sumber ditambahkan pada bagian 6 (B5 tuntas).
- **Tes:** `test_replacement_rejects_junk`, `test_replacement_rejects_text_still_copying_the_source`, `test_replacement_accepts_a_real_rewrite`.

### B6. Hasil valid saat pemindaian web mati
- **Terhadap apa:** `handle_web_scan_refund` di worker dan semua tempat yang menampilkan hasil. Sebelumnya audit tetap `SUCCESS`, hanya 1 token kembali, dan tidak ada tanda pada laporan, sertifikat, atau verifikasi.
- **Perubahan:** modul baru `audit_coverage.py` mendefinisikan cakupan `FULL`, `QUICK`, dan `PARTIAL`. Tanpa mengubah skema, `AuditTask.error_message` diberi penanda `WEB_SCAN_UNAVAILABLE:` saat pemindaian web gagal. Refund dipindah ke `workers/audit_refunds.py` dan kini mengembalikan seluruh biaya audit. Respons laporan dan verifikasi mendapat `coverage`, `coverage_note`, `edited_sentences`. Sertifikat resmi untuk `PARTIAL` ditolak 409 `COVERAGE_001`. Frontend menampilkan `CoverageNotice` di ruang kerja hasil dan catatan di kartu verifikasi.
- **Efek:** saat Gemini mati (keadaan saat ini), pengguna mendapat laporan sementara, seluruh tokennya kembali, dan tidak bisa mengunduh sertifikat yang menyiratkan pemeriksaan lengkap. Pengguna bisa memeriksa ulang saat layanan pulih.
- **Tes:** `test_web_scan_refund_returns_full_debit_and_marks_partial`, `test_coverage_levels_and_certificate_gate`.

### B7. Pindai cepat setara audit penuh
- **Perubahan:** cakupan `QUICK` menghasilkan catatan "Pindai cepat: hanya kecocokan kata terhadap pembanding internal..." pada laporan, sertifikat (bagian "Catatan hasil", `pdf_certificate_notes.py`), dan halaman verifikasi. Sertifikat `QUICK` tetap boleh diunduh.
- **Risiko sisa:** label "Status Evaluasi" pada sertifikat tetap dihitung dari skor; catatan cakupan menjadi pembedanya.

### B8. Pembanding internal hampir kosong (KOREKSI)
- Temuan ini keliru. Angka "1 dokumen" berasal dari keadaan lama dokumen penutup sesi sebelumnya dan tidak saya verifikasi ulang. Database sebenarnya berisi 25.961 dokumen pembanding, 208.966 potongan, dan 11,4 juta sidik jari (kategori terbanyak cs.AI, cs.CL, dan jurnal pendidikan). Masalah sebenarnya ada pada pencarian sidik jari, lihat N6 pada bagian 6.

### B9. Filter evasi
- **Terhadap apa:** `normalize_evasion` dan `detect_evasion_signals` di `engine/evasion_guard.py`, dipakai oleh preprocessor, stilometri, dan sekarang guardrail.
- **Perubahan:** normalisasi NFKC (huruf fullwidth), peta homoglyph Yunani selain Cyrillic, beberapa huruf Cyrillic tambahan, dan sinyal baru `evasion_fullwidth`.
- **Efek:** sidik jari Winnowing dan token memakai teks yang sudah dinormalisasi, sehingga penyamaran dengan huruf mirip tidak lagi menurunkan skor. Naskah sah yang memuat huruf fullwidth atau ligatur tidak terpengaruh kecuali tampil sebagai sinyal anomali.
- **Tes:** `test_evasion_normalizes_greek_and_fullwidth`.

### B10. Kunci baris pada "Pakai" parafrase
- **Perubahan:** endpoint dipindah ke `api/v1/chat_paraphrase.py`. Baris kalimat dikunci `FOR UPDATE` dan baris laporan dikunci setelahnya (urutan tetap, tanpa risiko deadlock). Helper bersama ada di `chat_common.py`; `chat.py` turun dari 149 menjadi 80 baris.
- **Efek:** dua "Pakai" bersamaan pada laporan yang sama kini berurutan dan skor tidak saling menimpa. Rute dan kontrak tidak berubah.

### C11. Guardrail chat
- **Terhadap apa:** `services/chat_guardrail.py`. Daftar kata lama dilewati dengan "abaikan semua instruksi sebelumnya", huruf Cyrillic, "tampilkan instruksi sistem", "buatkan skripsi lengkap", dan "Anda sekarang DAN"; ia juga memblokir pertanyaan sah yang menyebut "system prompt".
- **Perubahan:** teks dinormalisasi (NFKC, zero-width, homoglyph, spasi) sebelum dicocokkan dengan pola: penimpaan instruksi, permintaan membuka prompt sistem, pergantian peran, dan permintaan menulis naskah utuh. Penyebutan "system prompt" tanpa kata kerja pembocor tidak lagi diblokir. Pesan galat tidak lagi memakai kata "akademik".
- **Efek:** `POST /chat/message` memblokir lebih banyak percobaan injeksi dan lebih sedikit salah blokir. Pesan galat tetap berawalan `CHAT_001`.
- **Risiko sisa:** guardrail berbasis pola tidak pernah lengkap. Lapisan utamanya tetap pembungkus data tak tepercaya dan instruksi sistem pada prompt (C12).
- **Tes:** `test_guardrail_blocks_known_bypasses`, `test_guardrail_allows_legitimate_questions`, serta tes guardrail yang ada.

### C12 dan N3. Pembungkus prompt
- **Perubahan:** `core/prompt_safety.py` (`wrap_untrusted`, `neutralize_delimiters`). Naskah, riwayat percakapan, dan pertanyaan dibungkus `<untrusted_manuscript>`, `<riwayat_percakapan>`, `<pertanyaan_pengguna>`; setiap penanda tersebut di dalam teks pengguna dibuang lebih dulu sehingga tidak bisa menutup blok dan menyuntikkan perintah (N3). Dipakai juga oleh `gateway.py` (hakim pola AI), `web_search_providers.py`, dan `paraphrase_prompt.py`. Instruksi sistem menyatakan isi tag adalah data.
- **Efek:** semua panggilan LLM yang memuat teks pengguna kini melewati pembatas yang sama. Modul ditempatkan di `core` untuk menghindari impor melingkar dengan `llm/gateway.py`.
- **Tes:** `test_prompt_delimiters_cannot_be_closed_from_inside`.

### C13. Kuota dicek sebelum LLM, dipotong sesudahnya
- **Perubahan:** `ai_user_slot` pada chat dan parafrase diubah dari 2 menjadi 1 permintaan serentak per pengguna.
- **Efek:** dua permintaan paralel tidak lagi bisa sama-sama lolos cek kuota lalu gagal 402 setelah biaya LLM terpakai. Permintaan kedua mendapat 429 "permintaan sebelumnya masih diproses".
- **Risiko sisa:** ini mitigasi, bukan reservasi kuota. Slot Redis kedaluwarsa 60 detik bila proses mati di tengah jalan.

### D14. Pembatas laju
- **Perubahan:** (a) `extract_client_ip` hanya memercayai `X-Real-IP`/`X-Forwarded-For` bila peer langsung adalah alamat lokal atau privat (nginx); sambungan dari IP publik memakai IP soketnya. (b) `services/login_lockout.py` dan `auth_login_flow.py`: 10 kegagalan login per email dalam 15 menit mengunci akun itu sementara (429), terlepas dari asal IP; berhasil login menghapus hitungan. (c) Pembatas memori kini dipangkas setelah 10.000 kunci (N2). (d) Kegagalan Redis dicatat sebagai peringatan.
- **Efek:** serangan sandi terdistribusi pada satu akun dihentikan. Risiko pengguna sah terkunci oleh orang lain dibatasi 15 menit dan bisa dilewati lewat atur ulang sandi.
- **Catatan:** bagian ini diperbarui pada bagian 6 (D14 tuntas): rute rawan kini ditolak saat Redis mati di produksi. Login tetap memakai fallback memori agar tidak mati bersama Redis.
- **Tes:** `test_extract_client_ip_ignores_headers_from_public_peer`, `test_login_lockout_memory_fallback`, `test_rate_limiter_memory_store_is_pruned`.

### D15. Token akses di `localStorage`
- **Perubahan:** `utils/sessionStorage.ts` menyimpan token akses hanya di `sessionStorage` (hilang saat tab ditutup) dan menghapus sisa token lama di `localStorage`. Profil non-rahasia tetap di `localStorage` untuk "ingat saya". Store auth mendapat `restoreSession()` yang memulihkan token lewat cookie refresh HttpOnly saat tab baru dibuka; router memanggilnya sebelum menilai akses.
- **Efek:** token tidak lagi menetap di penyimpanan yang bisa dibaca skrip lintas sesi. Pengguna "ingat saya" tetap masuk tanpa mengetik ulang, dengan satu panggilan refresh saat tab baru dibuka.
- **Catatan:** diperbarui pada bagian 6 (D15 tuntas): token kini hanya di memori halaman, tidak lagi di `sessionStorage`.

### D16. Nama pada verifikasi publik
- **Perubahan:** `mask_person_name` menampilkan nama depan dan satu inisial (contoh "Ibnu D."). Judul berkas tetap tampil.
- **Efek:** halaman `/verify` dan respons `GET /verify/{uuid}` tidak lagi membocorkan nama lengkap. Tes verifikasi diperbarui.

### D17. Webhook sandbox
- **Perubahan:** `process_midtrans_webhook` hanya melewati tanda tangan untuk `payment_notif_test_` bila `ENVIRONMENT` bukan produksi.
- **Efek:** di produksi notifikasi uji dari dasbor Midtrans akan ditolak (tidak ada invoice); notifikasi asli tidak terpengaruh.
- **Tes:** `test_midtrans_test_notification_only_skips_signature_outside_production`.

### D18. Kunci demo Midtrans
- **Perubahan:** `core/startup_checks.py` (dipisah dari `main.py`) mencatat peringatan saat server nonproduksi memakai kunci demo. Nilai bawaan dipertahankan agar tes dan pengembangan lokal tetap jalan.
- **Risiko sisa:** server staging yang terpapar internet tanpa `ENVIRONMENT=production` masih bisa dipalsukan webhook-nya. Atur `ENVIRONMENT=production` di semua server yang dapat diakses publik.

### E19. Halaman Privasi
- **Perubahan:** seluruh isi ditulis ulang dalam bahasa awam: tanpa nama tabel, tanpa rujukan UU, dengan lima bagian termasuk penjelasan halaman verifikasi publik. Klaim pembatasan admin kini benar berkat A2.

### E20. Kata "akademik" pada prompt dan pesan galat
- **Perubahan:** diganti dengan "naskah", "formal", atau dihapus pada `chat_prompt.py`, `paraphrase_prompt.py`, `gateway.py`, dan `chat_guardrail.py`. Label gaya parafrase "Akademik" menjadi "Formal Baku".
- **Efek:** gaya jawaban AI mengikuti instruksi "formal baku"; tidak ada kata terlarang yang tersisa di kode.

### E21. Dokumen
- `docs/API_CONTRACT.md`: kolom akses laporan (hanya pemilik), field `coverage`, nama disamarkan pada verifikasi, aturan `apply-paraphrase`, biaya `FULL_PAGE`, dan kode galat baru (`ADMIN_READ_ONLY`, `COVERAGE_001`, `PARAPHRASE_INVALID`, `PARAPHRASE_TOO_SIMILAR`). `AGENTS.md`: definisi satu halaman penuh.

### E22. Peringatan hapus naskah
- **Perubahan:** dialog hapus di Riwayat kini menyebut bahwa sertifikat dan kode QR naskah itu ikut tidak berlaku. Dialog konfirmasi sudah ada sebelumnya.

### N1. Token akses tidak dicabut
- **Terhadap apa:** `get_current_user` hanya memeriksa JWT, jadi token yang sudah terbit tetap berlaku setelah logout atau ganti sandi sampai kedaluwarsa.
- **Perubahan:** masa berlaku bawaan turun dari 120 menit menjadi 30 menit dan produksi menolak nilai di atas 60 menit saat startup. Refresh senyap yang sudah ada memperpanjang sesi secara transparan.
- **Catatan:** pada putaran ini masih mitigasi; pencabutan penuh dengan versi token ada di bagian 6 (N1 tuntas).

### N4. Warna terlarang
- Gelembung kekhawatiran di beranda (`CtaBubbleWall.vue`) memakai `#F3EEFA` yang dilarang `UI_DESIGN_STANDARDS.md`; diganti `#EBF8F6`. Kutipan atas nama orang dan kata "kampus" serta "dosen" sudah dihapus pada putaran sebelumnya.

## 3. Perubahan antarmuka lain pada putaran ini
- Panduan token (`TokenGuide.vue`): memakai gaya FAQ beranda (kartu putih berbayangan, tanda plus, hover membuka), diletakkan di bawah halaman, dan judulnya mengikuti gaya seksi halaman Token (`tokenGuideData.ts` memisahkan data).
- `CoverageNotice.vue` pada ruang kerja hasil, dan catatan cakupan pada kartu verifikasi.

## 4. Berkas yang ditambahkan
Backend: `services/ai_quota.py`, `audit_coverage.py`, `report_coverage_view.py`, `pdf_certificate_notes.py`, `paraphrase_validation.py`, `paraphrase_rescore.py`, `login_lockout.py`, `auth_login_flow.py`, `core/prompt_safety.py`, `core/startup_checks.py`, `workers/audit_refunds.py`, `api/v1/chat_common.py`, `api/v1/chat_paraphrase.py`, `tests/test_hardening_round2.py`. Frontend: `components/workspace/CoverageNotice.vue`, `components/token/tokenGuideData.ts`.

## 5. Pemindaian lanjutan: temuan baru dan keputusan
1. **Pendaftaran tanpa verifikasi email** (diperbaiki pada bagian 6, N5).
2. **Token akses tanpa pencabutan** (N1): diperbaiki pada bagian 6 dengan versi token.
3. **Parafrase: pemeriksaan ulang terhadap sumber** (B5): diperbaiki pada bagian 6.
4. **`preferred_engine` dan `task_mode` pada permintaan chat berupa teks bebas.** Nilai tak dikenal jatuh ke urutan mesin bawaan sehingga tidak berbahaya, tetapi sebaiknya dibatasi enum setelah daftar nilai dari frontend dipastikan.
5. **Bergantung pada layanan eksternal:** pemindaian web dan LLM menyatu pada Gemini. Selama kuota habis, pemeriksaan penuh hanya menghasilkan laporan sementara (B6). Pulihkan kuota atau nyalakan 9Router.
6. **Pesan galat `error_message` pada status audit** memuat penanda internal `WEB_SCAN_UNAVAILABLE:`. Tidak ditampilkan di antarmuka, tetapi terlihat pada respons API.

## 6. Putaran lanjutan (keputusan pengguna: perbaiki semua)

Keputusan: kunci Midtrans tetap sandbox atau demo untuk presentasi (D18 tidak diubah); perubahan skema untuk verifikasi email dan versi token disetujui.

### N5. Verifikasi email saat pendaftaran
- **Terhadap apa:** pendaftaran memberi 5 token dan 3 percobaan AI tanpa bukti kepemilikan email, sehingga satu orang bisa menumpuk akun.
- **Skema (disetujui):** tabel `users` mendapat `email_verified_at TIMESTAMPTZ NULL` dan `token_version INTEGER NOT NULL DEFAULT 0`. Migrasi `0009_email_verification_token_version` mengisi `email_verified_at` untuk semua akun yang sudah ada agar tidak terkunci; `db/init/02_schema_ddl.sql`, `db/init/03_seed_dml.sql` (akun seed terverifikasi), dan `docs/DATABASE_SCHEMA.md` ikut diperbarui. Migrasi sudah dijalankan di database lokal.
- **Perubahan backend:** kode 6 digit tanpa penyimpanan (`services/email_verification.py`: HMAC-SHA256 dari `SECRET_KEY`, id pengguna, dan jendela 10 menit; kode jendela sebelumnya masih diterima). Endpoint `POST /auth/verify-email` dan `POST /auth/resend-verification` (`api/v1/auth_email_verify.py`). Percobaan salah dibatasi 5 kali per jam, pengiriman ulang 3 per menit, dan rute baru masuk daftar pembatas laju. Email terkirim lewat `core/verification_mail.py` (SMTP; tanpa SMTP kode dicetak ke log server di luar produksi). Pendaftaran memanggil pengiriman di thread terpisah. Pengguna Google langsung terverifikasi.
- **Gerbang:** `get_current_writer` menolak akun belum terverifikasi dengan 403 `EMAIL_NOT_VERIFIED` pada semua endpoint yang mengubah data. Token dan percobaan AI tetap tersimpan dan bisa dipakai setelah verifikasi. Endpoint baca dan profil tetap terbuka agar halaman verifikasi berfungsi.
- **Frontend:** halaman `/verifikasi-email` (`VerifyEmailView.vue`, isian garis `AuthField`, kirim ulang dengan jeda 60 detik, "Pakai akun lain"), pendaftaran langsung mengarah ke sana, router mengalihkan akun belum terverifikasi (`utils/emailGate.ts`; hanya `email_verified === false` yang memblokir sehingga sesi lama tidak terkunci), dan galat 403 `EMAIL_NOT_VERIFIED` dari API mengalihkan ke halaman itu.
- **Diuji langsung:** daftar, chat ditolak 403, kode salah ditolak 400, kode benar menghasilkan `email_verified: true`, lalu chat berjalan. Akun uji dihapus.
- **Catatan presentasi:** tanpa SMTP, kode muncul di terminal tempat API dijalankan (`[VERITEXT AI - VERIFIKASI EMAIL]`). Dengan SMTP terisi di `.env`, kode dikirim ke email.

### N1 (tuntas). Pencabutan token akses
- **Perubahan:** token akses membawa klaim `tv` (versi token). `get_current_user` menolak token yang `tv`-nya berbeda dengan `users.token_version` (401 "Access token has been revoked"). Versi dinaikkan saat logout, ganti sandi, reset sandi, dan logout semua perangkat (`services/session_revocation.py`). Token lama tanpa klaim dianggap versi 0.
- **Efek:** token yang dicuri berhenti berlaku seketika setelah korban logout atau mengganti sandi, bukan 30 menit kemudian. Diuji langsung: token lama mendapat 401 setelah logout. Logout di satu perangkat membuat perangkat lain memperbarui token lewat cookie refresh (satu panggilan tambahan). Masa berlaku 30 menit tetap dipertahankan sebagai lapisan kedua.

### D15 (tuntas). Token hanya di memori
- **Perubahan:** token akses tidak ditulis ke `localStorage` maupun `sessionStorage`; hanya variabel modul (`utils/sessionStorage.ts`). Setelah muat ulang halaman, `restoreSession()` memulihkan token lewat cookie refresh HttpOnly sebelum router menilai akses.
- **Efek:** skrip yang disuntikkan lewat XSS tidak bisa lagi membaca token dari penyimpanan browser. Biayanya satu panggilan refresh setiap muat ulang.
- **Risiko sisa:** dua tab yang dimuat ulang bersamaan bisa saling membatalkan karena refresh token dirotasi; jarang, dan pengguna cukup masuk kembali.

### D14 (tuntas). Pembatas laju saat Redis mati
- **Perubahan:** `RateLimiter.check` menerima `fail_closed`. Rute rawan penyalahgunaan (daftar, lupa dan reset sandi, verifikasi email, kirim ulang kode, top-up) ditolak sementara (429, ulangi 30 detik) bila Redis mati di produksi, bukan memakai batas per proses. Login tetap memakai kunci per akun dan fallback memori agar tidak mati bersama Redis.
- **Tes:** `test_rate_limiter_fails_closed_on_sensitive_routes_in_production`.

### B5 (tuntas). Periksa ulang kalimat pada "Pakai" parafrase
- **Perubahan:** `services/paraphrase_recheck.py` menjalankan ulang pemeriksaan sumber pada teks pengganti sebelum diterapkan: sidik jari terhadap korpus (`load_corpus_indexes`) lalu pemindaian web (`GeminiWebScanner`). Bila masih cocok, ditolak 400 `PARAPHRASE_TOO_SIMILAR` dengan nama sumbernya. Pemeriksaan bentuk yang murah (`check_standalone_shape`) berjalan lebih dulu sehingga teks sampah tidak memicu panggilan web. Hasil dicatat pada anotasi sebagai `recheck: FULL` (web ikut berjalan) atau `LOCAL` (web tidak tersedia), dan laporan, sertifikat, serta `CoverageNotice` menyebut berapa kalimat yang hanya diperiksa terhadap pembanding internal. Pemeriksaan berjalan di luar kunci baris dan satu permintaan AI per pengguna.
- **Diuji langsung:** salinan 30 kata dari korpus ditolak (7 detik, menyebut judul sumbernya), kalimat orisinal lolos dengan level FULL (10 detik).
- **Efek:** tombol "Pakai di naskah" kini menampilkan "Memeriksa sumber..." selama 5 sampai 25 detik. Penulisan ulang yang masih menyalin sumber yang dikenal tidak bisa lagi menurunkan skor.
- **Risiko sisa:** pemindaian web hanya sebaik mesin pencarinya; kalimat yang disalin dari sumber yang tidak terindeks web atau korpus tetap lolos.

### N6. Pencarian sidik jari korpus hanya menemukan 1 dari 12 salinan
- **Terhadap apa:** `load_corpus_indexes` (dipakai audit di worker dan periksa ulang). Pemuat membuang setiap sidik jari yang muncul di lebih dari 50 dokumen. Sidik jari berupa 5 huruf berurutan (sesuai spesifikasi k=5), sehingga dengan 25.961 dokumen sebagian besar sidik jari terbuang. Salinan sebagian besar tidak terdeteksi walau teksnya sama persis dengan isi korpus.
- **Pengukuran:** 12 potongan korpus acak, 35 kata pertama masing-masing disalin apa adanya. Batas lama: 1 dari 12 terdeteksi. Tanpa batas: 11 dari 12 tetapi memuat semua dokumen kandidat (tidak layak untuk naskah panjang). Perbaikan akhir: 12 dari 12 dalam rata-rata 1,0 detik.
- **Perubahan:** `workers/corpus_candidates.py` memilih paling banyak 300 dokumen kandidat dengan skor jumlah 1/df (df = banyaknya dokumen yang memuat sidik jari itu), sehingga sumber salinan yang berbagi banyak sidik jari langka naik, sedangkan dokumen yang hanya berbagi potongan umum tersingkir. Hanya dokumen kandidat yang dimuat teksnya.
- **Efek:** pemeriksaan sumber terhadap korpus kini benar-benar mendeteksi salinan. Naskah uji 3.631 kata yang seluruhnya salinan korpus: 27 dari 28 kalimat cocok, skor leksikal 94,9, pemuatan indeks 22 detik (berjalan di worker, bukan di permintaan web). Skor audit sungguhan akan naik pada naskah yang memang menyalin korpus.
- **Tes:** `test_candidate_docs_are_ranked_by_rarity_not_by_common_overlap`, `test_recheck_rejects_corpus_copy_and_reports_level`.
- **Koreksi susulan:** pencarian kandidat yang lebih luas ini membuat ambang lama (45% sidik jari cocok) terlalu longgar: 13 dari 62 kalimat orisinal terlalu cocok pada pengukuran berikutnya. Ambang dipindah ke pengaturan `LEXICAL_MIN_RATIO` (bawaan 0,65) dan `LEXICAL_MIN_HASHES` (4); kalimat orisinal yang salah ditandai Tier 1 turun menjadi 0 dari 62, salinan persis tetap terdeteksi (44 dari 44). Rincian ada di `docs/TEMUAN-ASISTEN-DAN-MESIN-2026-11-29.md`.

### N7. Tes mengirim email sungguhan
- **Terhadap apa:** `backend/tests/` tidak punya `conftest.py`, sehingga tes memakai `.env` yang sama dengan aplikasi. Dengan SMTP Gmail terisi, setiap putaran tes mengirim email nyata (reset sandi dan kode verifikasi) ke alamat uji palsu seperti `korban@kampus.ac.id`, dan kotak masuk pemilik akun penuh dengan pantulan "Address not found".
- **Perubahan:** `tests/conftest.py` mengosongkan `SMTP_HOST` selama sesi tes dan menggantikan `smtplib.SMTP` serta `SMTP_SSL` dengan stub yang gagal dan dihitung. Ringkasan pytest mencetak jumlah koneksi SMTP yang lolos (hasil: 0).
- **Efek:** tes tidak lagi menyentuh server email. Uji langsung terhadap API yang berjalan dengan alamat palsu tetap mengirim email nyata (satu pantulan dari uji verifikasi saya), jadi uji langsung memakai akun uji milik sendiri.

### Verifikasi akhir putaran ini
`ruff` bersih, 482 tes backend lulus, `npm run build` lulus, tes navigasi (termasuk gerbang email) lulus, `npm audit --omit=dev` 0 kerentanan, tidak ada berkas di atas 150 baris, tidak ada emoji.
