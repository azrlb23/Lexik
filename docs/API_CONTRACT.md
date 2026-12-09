# API Contract Specification: VeriText AI

Dokumen ini mendefinisikan kontrak pertukaran data RESTful API resmi antara Frontend Vue 3.5 SPA, Backend FastAPI 0.115, dan integrasi pihak ketiga (Midtrans Snap, Dual-Scope Academic APIs). Seluruh 25 endpoint dan 17 kode galat pada dokumen ini berkorespondensi 100% dengan `SDD_Sistem_Deteksi_Plagiarisme_Hybrid.md` Sub-bab 3.5 dan `docs/DATABASE_SCHEMA.md`.

---

## 1. Standar Format Respons (Envelope Pattern)

Seluruh endpoint API VeriText AI wajib mengembalikan respons dalam format pembungkus (*envelope*) standar berformat JSON (`Content-Type: application/json`).

### 1.1. Respons Sukses Standar
```json
{
  "success": true,
  "data": {},
  "message": "Deskripsi status operasi yang berhasil dilakukan.",
  "meta": {
    "timestamp": "2026-06-24T10:00:00.000Z",
    "version": "1.0",
    "request_id": "c1f7b8a2-3e4d-4a1b-9f2c-5d8e7a6b5c4d"
  }
}
```

### 1.2. Respons Galat Standar
```json
{
  "success": false,
  "error": {
    "code": "CHAT_001",
    "message": "Permintaan ditolak: Melanggar batas etika akademik (Academic Assistant Guardrail).",
    "details": null
  },
  "meta": {
    "timestamp": "2026-06-24T10:00:01.000Z",
    "version": "1.0",
    "request_id": "c1f7b8a2-3e4d-4a1b-9f2c-5d8e7a6b5c4d"
  }
}
```

---

## 2. Katalog Lengkap 25 Endpoint API per Modul

### 2.1. Modul Autentikasi dan Profil Akun (`mod-auth` — Endpoint Otentikasi & Google SSO)

| Method | Endpoint | Auth | Request Body | Response `data` | Deskripsi |
|---|---|---|---|---|---|
| `POST` | `/api/v1/auth/register` | Publik | `{"email": "str", "password": "str", "full_name": "str"}` | `{"access_token": "jwt", "token_type": "bearer", "user": {"id": "uuid", "email": "str", "full_name": "str", "role": "FREE", "token_balance": 5}}` | Registrasi akun baru mandiri; alokasi 5 Token & 3x Kuota Trial AI. |
| `POST` | `/api/v1/auth/login` | Publik | `{"email": "str", "password": "str"}` | `{"access_token": "jwt", "token_type": "bearer", "user": {"id": "uuid", "email": "str", "full_name": "str", "role": "FREE", "token_balance": 5}}` | Autentikasi email penuh & kata sandi; terbitkan JWT dan HttpOnly Refresh Cookie (7d). Alias dinonaktifkan. |
| `GET` | `/api/v1/auth/google/login` | Publik | Query: `intent=login\|reset` | `HTTP 307 Redirect` | Inisiasi Google OAuth 2.0; buat signed JWT `state` stateless (10m) dan redirect ke Google Auth. Return 503 jika `GOOGLE_CLIENT_ID` kosong. |
| `GET` | `/api/v1/auth/google/callback` | Publik | Query: `code`, `state` | `HTTP 307 Redirect` | Callback Google OAuth. Validasi signed `state`; jika `intent=reset` & user aktif: redirect `/reset-password?token=...`; jika `intent=login` & user ada: redirect `/auth/callback?code=...` (one-time exchange code 2m); jika user baru: redirect `/onboarding?ticket=...`. |
| `POST` | `/api/v1/auth/google/exchange` | Publik | `{"code": "str"}` | `{"access_token": "jwt", "token_type": "bearer", "user": {...}}` | Menukar one-time OAuth exchange code menjadi Access Token JWT dan menyetel HttpOnly Refresh Cookie (`7d`). |
| `POST` | `/api/v1/auth/google/verify` | Publik | `{"credential": "str"}` | `TokenResponse` / `HTTP 409` | Verifikasi Google ID Token (One Tap/GIS). Validasi audience & verified_email. Jika user ada: kembalikan TokenResponse; jika user baru: HTTP 409 `{"code": "SIGNUP_REQUIRED", "signup_ticket": "jwt"}`. |
| `POST` | `/api/v1/auth/google/complete` | Publik | `{"ticket": "str", "full_name": "str", "password": "str"}` | `{"access_token": "jwt", "token_type": "bearer", "user": {...}}` | Menyelesaikan pendaftaran akun Google dengan signup ticket; validasi password kuat; alokasi User FREE + TokenWallet 5 token & 3 trial AI secara atomik; set HttpOnly refresh cookie. |
| `POST` | `/api/v1/auth/refresh` | Refresh Cookie | `None` | `{"access_token": "jwt"}` | Rotasi refresh token di tabel `sessions` lewat HttpOnly cookie dan penerbitan Access Token JWT baru. |
| `POST` | `/api/v1/auth/logout` | Bearer JWT | `None` | `{}` | Pencabutan refresh token dari tabel `sessions` dan pembersihan cookie sesi peramban. |
| `POST` | `/api/v1/auth/logout-all` | Bearer JWT | `None` | `{}` | Mencabut seluruh sesi perangkat aktif milik pengguna pada tabel `sessions` dan membersihkan cookie sesi. |
| `GET` | `/api/v1/auth/me` | Bearer JWT | `None` | `{"id": "uuid", "email": "str", "full_name": "str", "role": "FREE/PREMIUM/ADMIN", "token_balance": 5, "email_verified": true}` | Mengambil profil pengguna aktif dan sisa saldo token komputasi. |
| `POST` | `/api/v1/auth/verify-email` | Bearer JWT | `{"code": "6 digit"}` | Profil pengguna dengan `email_verified: true` | Memverifikasi email dengan kode 6 digit yang dikirim saat pendaftaran (berlaku 10 sampai 20 menit, tanpa penyimpanan: HMAC dari id pengguna dan jendela waktu). Salah 5 kali mengunci percobaan selama 1 jam. |
| `POST` | `/api/v1/auth/resend-verification` | Bearer JWT | `None` | `{"sent": true}` | Mengirim ulang kode verifikasi (maks. 3 per menit). |
| `PATCH` | `/api/v1/auth/profile` | Bearer JWT | `{"full_name": "str"}` | `{"id": "uuid", "full_name": "str", ...}` | Memperbarui nama lengkap pengguna aktif. |
| `PATCH` / `POST` | `/api/v1/auth/change-password` | Bearer JWT | `{"old_password": "str", "new_password": "str"}` | `{}` | Memvalidasi kata sandi lama dan kebijakan sandi kuat, menyimpan hash Bcrypt baru, dan mencabut seluruh sesi aktif. |
| `DELETE` | `/api/v1/auth/me` | Bearer JWT | `None` | `{}` | Hard-delete cascading data pribadi & naskah pengguna sesuai UU PDP No. 27/2022. |
| `POST` | `/api/v1/auth/forgot-password` | Publik | `{"email": "str"}` | `{}` | Mengirim kode OTP 6-digit & tautan pemulihan via SMTP, menginvalidasi OTP lama, dan dibatasi *rate limit* (OWASP Zero-Leak). |
| `POST` | `/api/v1/auth/reset-password` | Publik | `{"token"?: "str", "email"?: "str", "otp"?: "str", "new_password": "str"}` | `{}` | Reset kata sandi via token tautan atau kode OTP 6-digit + email; dibatasi *rate limit*, validasi sandi kuat, dan revokasi sesi lama. |

---

### 2.2. Modul Dokumen dan Pra-pemrosesan (`mod-preprocessor` — 4 Endpoint)

| Method | Endpoint | Auth | Request Body | Response `data` | Deskripsi |
|---|---|---|---|---|---|
| `POST` | `/api/v1/documents/upload` | Bearer JWT | `multipart/form-data`: `file` (.pdf/.docx/.txt <= 15 MB) atau `text: str`, `title: str` | `{"document_id": "uuid", "title": "str", "file_size_bytes": 1450200, "word_count": 2150, "token_cost": 1, "sentences_count": 84, "is_valid": true}` | Validasi magic bytes MIME, ekstraksi teks, segmentasi kalimat, cek batas 2.500 kata `FREE`, dan hitung biaya token $\min(5, \lceil \text{kata}/2500 \rceil)$. |
| `POST` | `/api/v1/documents/estimate` | Bearer JWT | `multipart/form-data`: `file` (.pdf/.docx/.txt <= 15 MB) | `{"word_count": 5100, "token_cost": 3, "within_plan": true, "max_free_words": 2500}` | Menghitung jumlah kata dan biaya audit tanpa menyimpan berkas dan tanpa memotong saldo. Biaya = `min(5, ceil(kata / 2500))` token. `within_plan` bernilai `false` bila akun FREE melebihi 2.500 kata. |
| `GET` | `/api/v1/documents` | Bearer JWT | Query: `page=1&limit=20` | `{"total": 12, "items": [{"id": "uuid", "title": "str", "word_count": 2150, "token_cost": 1, "created_at": "datetime"}]}` | Mengambil daftar riwayat naskah milik pengguna aktif. |
| `GET` | `/api/v1/documents/{id}` | Bearer JWT | `None` | `{"id": "uuid", "title": "str", "original_filename": "str", "word_count": 2150, "token_cost": 1, "created_at": "datetime"}` | Mengambil detail metadata naskah spesifik milik pengguna aktif. |
| `DELETE` | `/api/v1/documents/{id}` | Bearer JWT | `None` | `{"document_id": "uuid", "status": "PERMANENTLY_DELETED"}` | Mengeksekusi hard-delete cascading (SQL `DELETE`, bukan penandaan status; sertifikat/QR naskah itu ikut tidak valid) berkas fisik, rekaman `documents`, `audit_tasks`, `audit_sentences`, `audit_reports`, `chat_sessions`, dan `chat_messages` (UU PDP). |

---

### 2.3. Modul Pipeline Audit Deteksi Plagiarisme (`mod-pipeline-*` — 3 Endpoint)

| Method | Endpoint | Auth | Request Body | Response `data` | Deskripsi |
|---|---|---|---|---|---|
| `POST` | `/api/v1/audits/execute` | Bearer JWT | `{"document_id": "uuid"}` | `{"task_id": "uuid", "status": "QUEUED", "tokens_deducted": 1, "new_balance": 4}` | Memotong saldo `token_wallets` secara atomik (`SELECT ... FOR UPDATE`), mencatat `DEBIT_AUDIT` di `token_transactions`, dan mengirim task ke Celery Redis. |
| `GET` | `/api/v1/audits/{task_id}/status` | Bearer JWT | `None` | `{"task_id": "uuid", "status": "PROCESSING", "progress_pct": 65, "current_step": "Step 2: Semantic SBERT", "report_id": "uuid\|null"}` | Endpoint smart polling adaptif (3s saat `QUEUED`, 1.5s saat `PROCESSING`) untuk memantau penyelesaian audit. |
| `GET` | `/api/v1/audits/{id}/report` | Bearer JWT | `None` | `{"report_id": "uuid", "task_id": "uuid", "composite_score": 18.5, "tiers": {"lexical": 22.0, "semantic": 15.0, "stylometric": 8.0}, "sentences": [...], "sources": [...]}` | Mengambil data lengkap laporan naskah beranotasi Interactive Heatmap (`NONE`, `RED`, `ORANGE`, `YELLOW`, `RESOLVED_GREEN`) dan daftar sumber. |

---

### 2.4. Modul AI Chatbot Asisten dan Parafrase Instan (`mod-assistant` — 3 Endpoint)

| Method | Endpoint | Auth | Request Body | Response `data` | Deskripsi |
|---|---|---|---|---|---|
| `POST` | `/api/v1/chat/message` | Bearer JWT | `{"document_ids": ["uuid"] (maks. 3, opsional), "document_id": "uuid\|null" (lama, setara satu elemen document_ids), "session_id": "uuid\|null", "sentence_id": "uuid\|null", "prompt": "str (1-4000)"}` | `{"message_id": "uuid", "session_id": "uuid", "role": "ASSISTANT", "content": "str", "active_engine": "GEMINI_FLASH\|DEEPSEEK_9ROUTER", "ai_trial_remaining": 2, "balance": 4, "ai_chat_allowance_remaining": 9, "citations": [{"key": "S1", "document_id": "uuid", "report_id": "uuid\|null", "sentence_id": "uuid\|null", "excerpt": "str"}], "references": [{"line": "str", "status": "VERIFIED\|UNVERIFIED\|MISMATCHED_DOI\|UNKNOWN", "url": "str\|null"}]}` | Kutipan naskah diberi nomor `[S#]` pada prompt dan jawaban; hanya kutipan yang dirujuk jawaban yang dikembalikan, dan tersimpan di `chat_messages.suggested_options` sehingga tampil lagi pada riwayat. Pertanyaan yang meminta bagian yang disorot ("highlight", "sorot", "warna merah", dan sejenisnya) dijawab langsung dari laporan audit terbaru tanpa AI (`active_engine` "Data laporan (tanpa AI)", kuota tidak dipotong) dengan penanda `[H#]` yang menaut ke kalimat di ruang kerja. Jawaban mode sitasi atau yang memuat DOI diperiksa ke Crossref/OpenAlex (maks. 10 detik) dan tiap rujukan diberi status. Tanpa `session_id` membuat sesi baru yang terhubung ke `document_ids`; dengan `session_id` melanjutkan sesi (naskah konteks diambil dari sesi). Naskah harus milik pengguna (`DOC_004`, 404). Enam kalimat paling relevan per naskah dipilih dengan embedding MiniLM lalu masuk ke prompt bersama enam pesan terakhir. Memeriksa Academic Guardrail (`CHAT_001`), memotong 1 kuota trial (`FREE`) atau 1 sub-kredit chat (`PREMIUM`: 1 Token = 10 interaksi), dan memanggil Dual-Engine LLM Gateway. |
| `GET` | `/api/v1/chat/sessions` | Bearer JWT | `None` | `[{"id": "uuid", "title": "str", "document_ids": ["uuid"], "last_message": "str\|null", "message_count": 4, "updated_at": "iso8601"}]` | Daftar sesi asisten milik pengguna, terbaru lebih dulu. |
| `GET` | `/api/v1/chat/sessions/{id}/messages` | Bearer JWT | `None` | `[{"id": "uuid", "role": "USER\|ASSISTANT", "content": "str", "mode": "CONSULTATION", "created_at": "iso8601"}]` | Riwayat pesan sesi, urut waktu naik. Sesi milik orang lain mengembalikan 404. |
| `DELETE` | `/api/v1/chat/sessions/{id}` | Bearer JWT | `None` | `{}` | Menghapus sesi beserta seluruh pesannya secara permanen. |
| `POST` | `/api/v1/chat/paraphrase` | Bearer JWT | `{"sentence_id": "uuid", "mode": "SENTENCE\|PARAGRAPH\|FULL_PAGE"}` | `{"sentence_id": "uuid", "mode": "SENTENCE", "variations": [{"option_id": 1, "style": "Formal", "text": "str", "predicted_score": 8.5}, ...]}` | Menghasilkan 3 variasi parafrase ilmiah dalam `suggested_options` JSONB lengkap dengan prediksi penurunan skor kemiripan. Mode `FULL_PAGE` (satu halaman = 1.800 karakter) dihitung setara 5 interaksi, sehingga 1 Token mencakup 2 halaman; `SENTENCE` dan `PARAGRAPH` 1 interaksi. Setiap variasi memuat `source_overlap_pct` dan `similar_to_source` (tumpang tindih kata dengan sumber yang cocok pada kalimat; 50% ke atas ditandai dan diurutkan paling akhir), dan sumber itu ikut dimasukkan ke prompt agar variasi menjauhi susunan sumber. Hanya `PREMIUM` dan email terverifikasi (`FREE` mendapat 403 `PREMIUM_REQUIRED`); `ADMIN` ditolak 403 `ADMIN_READ_ONLY`. |
| `POST` | `/api/v1/chat/apply-paraphrase` | Bearer JWT | `{"sentence_id": "uuid", "selected_text": "str"}` | `{"sentence_id": "uuid", "current_text": "str", "match_type": "RESOLVED_GREEN", "new_similarity": 6.2, "new_composite_score": 14.1, "is_modified": true}` | Mengganti `current_text` pada `audit_sentences` secara in-place, menghitung ulang skor komposit di `audit_tasks`, dan mengubah `match_type` menjadi `RESOLVED_GREEN`. Teks pengganti divalidasi di server: harus kalimat utuh dengan panjang wajar (0,5x sampai 3x kata asli, bukan teks berulang atau acak; `400 PARAPHRASE_INVALID`), tidak identik atau terlalu mirip dengan kalimat asli untuk `RED`/`ORANGE` (tumpang tindih kata di bawah 60%) dan tidak terlalu mirip dengan sumber yang cocok (di bawah 50%) (`400 PARAPHRASE_TOO_SIMILAR`). Sebelum diterapkan, teks pengganti diperiksa ulang terhadap pembanding internal (sidik jari korpus) dan pemindaian web (butuh 5 sampai 25 detik); bila masih cocok ditolak `400 PARAPHRASE_TOO_SIMILAR`. Anotasi yang diganti diberi `user_edited: true` dan `recheck: FULL|LOCAL` (`LOCAL` bila pemindaian web tidak tersedia); laporan dan sertifikat mencatat jumlahnya. Baris kalimat dan laporan dikunci `FOR UPDATE` selama penghitungan ulang. |
| `POST` | `/api/v1/chat/messages/{id}/remove-reference` | Bearer JWT (writer) | `{"line": "str"}` | Pesan terbaru (`content` tanpa baris itu, `references` tanpa entri itu) | Menghapus satu rujukan yang belum terverifikasi dari jawaban asisten milik pengguna; 404 bila pesan atau rujukan tidak ada. |

---

### 2.5. Modul Pelaporan, Sertifikasi dan Verifikasi Publik (`mod-report` — 2 Endpoint)

| Method | Endpoint | Auth | Request Body | Response `data` | Deskripsi |
|---|---|---|---|---|---|
| `GET` | `/api/v1/reports/{id}` | Bearer JWT (hanya pemilik; `ADMIN` ditolak 403 karena tidak boleh membuka isi naskah) | `None` | `{"id": "uuid", "audit_task_id": "uuid", "score_composite": 62.75, "coverage": "FULL\|QUICK\|PARTIAL", "coverage_note": "str\|null", "edited_sentences": 0, "heatmap_annotations": [{"start": 0, "end": 85, "color": "RED", "tier": "T1", "similarity": 0.41, "sentence_id": "uuid", "text_snippet": "str"}], "matched_sources": [...], "document_text": "str"}` | `{id}` boleh ID laporan atau ID tugas audit. Setiap anotasi menyertakan `sentence_id` (dicocokkan lewat rentang karakter) agar parafrase dapat menargetkan kalimat. |
| `GET` | `/api/v1/reports/{id}/export-pdf` | Bearer JWT (`PREMIUM`) | `None` | Binary stream: `application/pdf` | Mengunduh Laporan Audit Resmi PDF beresolusi cetak berstempel digital dan Dynamic QR Code (`REP_001` jika diakses oleh `FREE`). Ditolak `409 COVERAGE_001` bila pemindaian web gagal saat pemeriksaan (`coverage = PARTIAL`); sertifikat `QUICK` memuat catatan cakupan. |
| `GET` | `/api/v1/verify/{uuid}` | Publik | `None` | `{"is_valid": true, "verification_uuid": "uuid", "document_title": "str", "user_name": "str (disamarkan: nama depan + satu inisial)", "audit_date": "datetime", "score_composite": 14.1, "coverage": "FULL\|QUICK\|PARTIAL", "coverage_note": "str\|null", "edited_sentences": 0, "tier_scores": {"lexical": 8.0, "semantic": 18.0, "stylometric": 22.0}, "message": "str"}` | Portal validasi publik tanpa login untuk memverifikasi keaslian sertifikat via `verification_uuid` (`REP_002` jika tidak ditemukan/dihapus). |

---

### 2.6. Modul Monetisasi Billing dan Pemantauan Admin (`mod-billing` & `mod-admin` — 7 Endpoint)

| Method | Endpoint | Auth | Request Body | Response `data` | Deskripsi |
|---|---|---|---|---|---|
| `POST` | `/api/v1/billing/topup` | Bearer JWT | `{"package_id": "pkg_starter\|pkg_skripsi_pro\|pkg_riset_intensif\|pkg_tokens", "token_amount": 12}` | `{"order_id": "str", "snap_token": "str", "gross_amount": 25000, "package_name": "str", "token_amount": 15, "payment_ready": true, "client_key": "str\|null", "is_production": false}` | Endpoint yang dipakai antarmuka saat ini. Bila kunci server Midtrans asli terisi, backend membuat transaksi Snap (`payment_ready: true`, `snap_token` asli) dan frontend membuka `snap.js`; bila masih kunci contoh, `payment_ready: false` dan invoice hanya dicatat. Paket: Starter 15 token Rp 25.000, Skripsi Pro 50 token Rp 65.000, Riset Intensif 150 token Rp 150.000. `pkg_tokens` = satuan Rp 2.000 per token, `token_amount` wajib 5 sampai 500 (di luar itu 400). |
| `POST` | `/api/v1/billing/webhook` | Midtrans SHA-512 | `{"order_id": "str", "status_code": "200", "gross_amount": "25000.00", "signature_key": "str", "transaction_status": "settlement"}` | `{"status": "ok"}` | Memvalidasi signature SHA-512, mengunci baris `invoices` & `token_wallets` (`FOR UPDATE`), memperbarui status ke `SETTLEMENT`, menambah saldo token, dan mengubah `users.role = 'PREMIUM'`. |
| `GET` | `/api/v1/billing/invoices` | Bearer JWT | `None` | `{"items": [{"order_id": "str", "purchase_scheme": "BY_PACKAGE", "token_amount": 15, "gross_amount": 25000, "status": "SETTLEMENT", "settled_at": "datetime"}]}` | Menampilkan riwayat transaksi pembayaran pengguna aktif beserta tautan unduh Invoice PDF. |
| `POST` | `/api/v1/billing/invoices/{order_id}/resume` | Bearer JWT (`FREE`/`PREMIUM`) | `None` | `{"order_id": "str", "snap_token": "str", "gross_amount": 65000, "package_name": "str", "token_amount": 50, "payment_ready": true, "client_key": "str", "is_production": false}` | Melanjutkan pembayaran faktur milik sendiri yang masih `PENDING` dan belum kedaluwarsa (token Snap yang sama dipakai membuka ulang jendela Midtrans). Faktur yang sudah lewat batas waktu ditandai `EXPIRED` dan dijawab `409`; status selain `PENDING` dijawab `409`; faktur milik pengguna lain dijawab `404`. Admin ditolak `403` (baca-saja). |
| `GET` | `/api/v1/admin/analytics` | Bearer JWT (`ADMIN`) | `None` | `{"total_documents": 1420, "avg_similarity": 16.4, "total_revenue": 8450000, "active_users": 640}` | Dasbor statistik analitik global penggunaan sistem (murni HTTP `GET` / 100% Read-Only). |
| `GET` | `/api/v1/admin/transactions` | Bearer JWT (`ADMIN`) | Query: `limit=50` | `{"total_revenue": 8450000, "items": [{"order_id": "str", "gross_amount": 25000, "status": "SETTLEMENT", "settled_at": "datetime"}]}` | Log riwayat transaksi pembayaran Midtrans secara real-time (murni HTTP `GET` / 100% Read-Only). |
| `GET` | `/api/v1/admin/system-health` | Bearer JWT (`ADMIN`) | `None` | `{"celery_workers": 4, "queue_depth": 2, "redis_mem_mb": 145, "pgvector_latency_ms": 18}` | Telemetri kesehatan infrastruktur Celery worker, Redis, dan pgvector (murni HTTP `GET` / 100% Read-Only). |
| `GET` | `/api/v1/admin/audit-logs` | Bearer JWT (`ADMIN`) | Query: `action_type`, `result` (`SUCCESS\|FAILED`), `page=1`, `limit=20` | `{"items": [{"timestamp": "datetime", "actor_id": "uuid", "event_type": "LOGIN_FAILURE", "ip_address": "str", "description": "str"}], "total": 100, "page": 1, "limit": 20, "pages": 5}` | Meninjau rekaman log audit keamanan sistem pada tabel `audit_logs` dengan filter opsional `action_type` dan `result` (murni HTTP `GET` / 100% Read-Only). |
| `GET` | `/api/v1/admin/users` | Bearer JWT (`ADMIN`) | Query: `q`, `role`, `page=1`, `limit=20` | `{"items": [{"id": "uuid", "full_name": "str", "email": "str", "role": "FREE\|PREMIUM\|ADMIN", "is_active": true, "balance": 5, "ai_trial_remaining": 3, "audit_count": 2, "is_locked": false, "created_at": "datetime"}], "total": 50, "page": 1, "limit": 20, "pages": 3}` | Daftar ringkasan akun pengguna terpaginasi tanpa kredensial sensitif (`password_hash` tidak pernah dikembalikan; murni HTTP `GET` / 100% Read-Only). |
| `GET` | `/api/v1/admin/overview` | Bearer JWT (`ADMIN`) | Query: `days=14` (`7-30`) | `{"new_users_7d": 12, "audits_today": 18, "tokens_spent_30d": 140, "role_distribution": {"FREE": 400, "PREMIUM": 238, "ADMIN": 2}, "trends": [{"date": "YYYY-MM-DD", "audits": 5, "revenue": 50000}]}` | Agregasi metrik KPI ringkasan, distribusi peran, serta tren harian audit dan pendapatan (murni HTTP `GET` / 100% Read-Only). |
| `GET` | `/api/v1/admin/invoices` | Bearer JWT (`ADMIN`) | Query: `status`, `page=1`, `limit=20` | `{"summary": {"total_revenue": 8450000, "paid": 120, "pending": 4, "failed": 3, "top_package": "Paket Skripsi Pro"}, "items": [{"id": "uuid", "order_id": "str", "user_id": "uuid", "package_name": "str", "token_amount": 50, "gross_amount": 65000, "payment_method": "str\|null", "status": "SETTLEMENT", "paid_at": "datetime\|null", "created_at": "datetime"}], "total": 127, "page": 1, "limit": 20, "pages": 7}` | Ringkasan status faktur Midtrans serta daftar invoice terpaginasi dengan filter status opsional (murni HTTP `GET` / 100% Read-Only). |
| `GET` | `/api/v1/admin/system-extras` | Bearer JWT (`ADMIN`) | `None` | `{"failed_audits_24h": 1, "queued_audits": 2, "processing_audits": 1}` | Penghitung status antrean audit (`QUEUED`, `PROCESSING`) dan kegagalan 24 jam terakhir (murni HTTP `GET` / 100% Read-Only). |

---

## 3. Katalog Lengkap 17 Kode Galat Terpusat (Selaras SDD Tabel 3.11)

| Kode Error | HTTP Status | Deskripsi Standar | Endpoint Terkait |
|---|---|---|---|
| `AUTH_001` | `401 Unauthorized` | Email atau kata sandi tidak valid. | `POST /api/v1/auth/login` |
| `AUTH_002` | `401 Unauthorized` | Access token JWT telah kedaluwarsa atau signature tidak valid. | Seluruh endpoint terproteksi |
| `AUTH_003` | `403 Forbidden` | Peran pengguna tidak memiliki hak akses (RBAC violation). | `/api/v1/admin/*`, `/reports/{id}/export-pdf` |
| `DOC_001` | `413 Payload Too Large` | Ukuran berkas naskah yang diunggah melebihi batas maksimum 15 MB. | `POST /api/v1/documents/upload` |
| `DOC_002` | `400` / `422` | Berkas ditolak: nama tanpa ekstensi, berjalur, berekstensi ganda, atau ekstensi selain `.pdf`/`.docx`/`.txt` (400); isi tidak sesuai ekstensi atau MIME (PDF harus diawali `%PDF-`, DOCX harus ZIP berisi `word/document.xml`, TXT tanpa byte NUL dan dapat didekode), DOCX berpotensi ZIP bomb (hasil dekompresi > 50 MB atau rasio > 100x), atau PDF > 400 halaman (422). | `POST /api/v1/documents/upload`, `POST /api/v1/documents/estimate` |
| `DOC_003` | `422 Unprocessable Entity` | Naskah memiliki kurang dari 50 kata (tidak memenuhi syarat analisis). Berkas tidak disimpan dan saldo tidak dipotong. Juga berlaku pada estimasi. | `POST /api/v1/documents/upload`, `POST /api/v1/documents/estimate` |
| `DOC_006` | `422` / `429` | Pembatas beban: ekstraksi teks melebihi 30 detik (422); pengguna sudah memiliki 3 audit berstatus `QUEUED`/`PROCESSING` (429); lebih dari 10 unggahan atau estimasi per menit per pengguna (429, header `Retry-After: 60`; pembatas dilewati bila Redis tidak tersedia). | `POST /api/v1/documents/upload`, `POST /api/v1/documents/estimate` |
| `DOC_004` | `404 Not Found` | Dokumen yang diminta tidak ditemukan atau bukan milik pengguna aktif. | `GET/DELETE /api/v1/documents/{id}` |
| `DOC_005` | `402 Payment Required` | Naskah akun FREE melebihi batas 2.500 kata per dokumen. Berkas tidak disimpan dan saldo tidak dipotong. | `POST /api/v1/documents/upload`, `POST /api/v1/audits/start` |
| `AUDIT_001` | `402 Payment Required` | Saldo token tidak mencukupi untuk melakukan pemeriksaan naskah. | `POST /api/v1/audits/execute` |
| `AUDIT_002` | `400 Bad Request` | Batas kata Free User terlampaui (maksimal 2.500 kata per dokumen). | `POST /api/v1/audits/execute` |
| `CHAT_001` | `400 Bad Request` | Pelanggaran Guardrail: Permintaan di luar lingkup analisis naskah, upaya mengubah aturan sistem, atau permintaan menulis naskah utuh ditolak (teks dinormalisasi Unicode sebelum diperiksa). | `POST /api/v1/chat/message` |
| `CHAT_002` | `402 Payment Required` | Batas kuota Trial AI Chatbot/Parafrase (3x) untuk Free User telah habis. | `POST /api/v1/chat/*` |
| `AI_001` | `503 Service Unavailable` | Tidak ada mesin AI (Gemini maupun cadangan) yang menjawab. Kuota dan saldo tidak dipotong (transaksi di-rollback). Tidak ada jawaban atau variasi tiruan yang dikembalikan. | `POST /api/v1/chat/message`, `POST /api/v1/chat/paraphrase` |
| `BILL_001` | `403 Forbidden` | Verifikasi signature SHA-512 webhook Midtrans gagal (untrusted source). | `POST /api/v1/billing/webhook` |
| `BILL_002` | `404 Not Found` | Nomor order transaksi pembayaran tidak ditemukan di basis data. | `POST /api/v1/billing/webhook` |
| `BILL_003` | `400 Bad Request` | Transaksi pembayaran telah kedaluwarsa atau dibatalkan oleh pengguna. | `POST /api/v1/billing/topup` |
| `BILL_004` | `400 Bad Request` | Jumlah token yang dibeli kurang dari batas minimum pembelian (min. 5 token). | `POST /api/v1/billing/topup` |
| `REP_001` | `403 Forbidden` | Unduh laporan PDF resmi hanya dapat diakses oleh akun Premium User. | `GET /api/v1/reports/{id}/export-pdf` |
| `REP_002` | `404 Not Found` | Kode QR atau sertifikat verifikasi keaslian naskah tidak valid/dihapus. | `GET /api/v1/verify/{uuid}` |
| `EMAIL_NOT_VERIFIED` | `403 Forbidden` | Email belum diverifikasi: akun hanya boleh membaca dan memverifikasi email. Token dan percobaan AI tersimpan, tetapi baru bisa dipakai setelah verifikasi. | `POST/DELETE` pada `/documents`, `/audits`, `/chat`, `/billing/topup` |
| `ADMIN_READ_ONLY` | `403 Forbidden` | Akun `ADMIN` hanya pemantau dan tidak boleh memanggil endpoint yang mengubah data (unggah, audit, chat, parafrase, top-up, hapus). | `POST/DELETE` pada `/documents`, `/audits`, `/chat`, `/billing/topup` |
| `COVERAGE_001` | `409 Conflict` | Sertifikat resmi ditahan karena pemindaian web gagal saat pemeriksaan; seluruh token sudah dikembalikan. | `GET /api/v1/reports/{id}/export-pdf` |
| `PARAPHRASE_INVALID` | `400 Bad Request` | Teks pengganti bukan kalimat utuh yang wajar. | `POST /api/v1/chat/apply-paraphrase` |
| `PARAPHRASE_TOO_SIMILAR` | `400 Bad Request` | Teks pengganti masih terlalu mirip dengan kalimat asli atau sumber yang cocok. | `POST /api/v1/chat/apply-paraphrase` |
