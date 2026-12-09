# Parafrase Sadar Bagian Dokumen: Rencana Implementasi

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Mendeteksi dengan akurat bagian dokumen (sampul, abstrak, daftar isi, bab, tabel, daftar pustaka, dan sebagainya) lalu mengirim konteks bagian itu secara eksplisit ke LLM saat parafrase.

**Architecture:** Ekstraksi teks yang ada dibungkus agar juga menghasilkan catatan per baris (ukuran huruf, tebal, baris tabel) dengan offset karakter yang sama dengan teks. Pendeteksi berbasis aturan membaca catatan itu dan menghasilkan peta bagian yang disimpan sebagai berkas samping. Saat parafrase, peta dimuat (atau dibangun ulang bila belum ada), konteks dirangkai, lalu prompt parafrase memuatnya. Satu panggilan LLM, tanpa model baru.

**Tech Stack:** Python 3.12, pdfplumber, python-docx, reportlab (untuk fixture uji), FastAPI, pytest, ruff. Tidak ada dependensi baru dan tidak ada migrasi.

**Spec:** `docs/superpowers/specs/2026-12-09-paraphrase-section-context-design.md`

## Global Constraints

- Setiap berkas kode baru maksimal 150 baris dan satu tanggung jawab (AGENTS.md).
- Tanpa emoji di kode, komentar, pesan API, dan dokumen.
- Tidak menambah dependensi dan tidak mengubah skema database.
- Tidak boleh menambah model ke memori server (7,75 GB, worker sudah ~3,4 GB).
- Pendeteksi tidak boleh menggagalkan audit: kegagalan berarti tanpa peta (semua `UMUM`), tidak ada galat.
- Berkas samping peta bagian wajib terhapus bersama teks cache saat naskah dihapus (UU PDP, hard-delete).
- Label hanya dipakai bila yakin; ragu berarti `UMUM`. Salah label lebih buruk daripada tanpa label.
- Jalankan `./venv/bin/pytest` dan `./venv/bin/ruff check app tests` di `backend/` setelah tiap tugas. Jangan commit sebelum pengguna menyetujui; commit tanpa Co-Authored-By.

## Review Focus

- Baris daftar isi memuat kata judul bab ("BAB I PENDAHULUAN ..... 1"); tidak boleh dianggap judul bab baru. Ditutup di Task 3.
- Naskah tanpa judul sama sekali (teks polos, hasil pindai): semua `UMUM`, parafrase tetap jalan dengan aturan umum. Task 3 dan 6.
- Naskah berbahasa Inggris atau campuran (ABSTRACT, Introduction, Methods). Task 2 dan 3.
- Kalimat isi yang kebetulan berawalan kata bagian ("Kesimpulan sementara menunjukkan...") atau menyebut "Tabel 2.1 menunjukkan..." tidak boleh dianggap judul atau keterangan tabel. Task 2.
- Berkas samping basi (naskah berubah atau teks tak cocok): diabaikan, dibangun ulang. Task 4.

---

### Task 1: Tipe bagian dan kosakata judul

**Files:**
- Create: `app/engine/section_types.py`
- Test: `tests/test_section_types.py`

**Interfaces:**
- Produces: `class SectionType(str, Enum)` dengan anggota `COVER, PENGESAHAN, ABSTRAK, KATA_PENGANTAR, DAFTAR_ISI, DAFTAR_TABEL, DAFTAR_GAMBAR, DAFTAR_LAMPIRAN, GLOSARIUM, PENDAHULUAN, TINJAUAN_PUSTAKA, METODE, HASIL_PEMBAHASAN, KESIMPULAN, DAFTAR_PUSTAKA, LAMPIRAN, JUDUL_BAGIAN, TABEL_ISI, TABEL_KETERANGAN, GAMBAR_KETERANGAN, UMUM`.
- Produces: `HEADING_PATTERNS: dict[SectionType, re.Pattern[str]]` (dicocokkan pada teks judul yang sudah dibuang penomoran dan diubah huruf kecil) dan `REFUSED: frozenset[SectionType]`.
- Produces: `def match_heading(line_text: str) -> SectionType | None`.

- [ ] **Step 1: Tulis tes yang gagal.** `test_match_heading_indonesian_and_english` memeriksa: `"ABSTRAK"`, `"Abstract"` -> `ABSTRAK`; `"BAB I PENDAHULUAN"`, `"1. Introduction"`, `"I. PENDAHULUAN"` -> `PENDAHULUAN`; `"BAB II TINJAUAN PUSTAKA"`, `"Landasan Teori"`, `"Literature Review"` -> `TINJAUAN_PUSTAKA`; `"BAB III METODE PENELITIAN"`, `"Methods"`, `"Research Methodology"` -> `METODE`; `"BAB IV HASIL DAN PEMBAHASAN"`, `"Results and Discussion"` -> `HASIL_PEMBAHASAN`; `"BAB V PENUTUP"`, `"KESIMPULAN DAN SARAN"`, `"Conclusion"` -> `KESIMPULAN`; `"DAFTAR PUSTAKA"`, `"References"`, `"Bibliography"` -> `DAFTAR_PUSTAKA`; `"GLOSARIUM"`, `"Glossary"` -> `GLOSARIUM`; `"DAFTAR ISI"`, `"Table of Contents"` -> `DAFTAR_ISI`; `"DAFTAR TABEL"` -> `DAFTAR_TABEL`; `"DAFTAR GAMBAR"` -> `DAFTAR_GAMBAR`; `"LEMBAR PENGESAHAN"` -> `PENGESAHAN`; `"KATA PENGANTAR"`, `"Acknowledgments"` -> `KATA_PENGANTAR`; `"LAMPIRAN 1"`, `"Appendix A"` -> `LAMPIRAN`.
- [ ] **Step 2: Tes negatif.** `test_match_heading_rejects_body_sentences`: `"Kesimpulan sementara menunjukkan bahwa hasilnya baik."`, `"Hasil dan pembahasan akan diuraikan pada bab berikutnya karena panjang."`, `""`, dan teks lebih dari 90 karakter mengembalikan `None`. `test_refused_covers_non_paraphrasable` memastikan `COVER, PENGESAHAN, DAFTAR_ISI, DAFTAR_TABEL, DAFTAR_GAMBAR, DAFTAR_LAMPIRAN, DAFTAR_PUSTAKA, JUDUL_BAGIAN, TABEL_ISI, TABEL_KETERANGAN, GAMBAR_KETERANGAN` ada di `REFUSED` dan `ABSTRAK, PENDAHULUAN, METODE, KESIMPULAN, UMUM` tidak.
- [ ] **Step 3: Jalankan, pastikan gagal** (`./venv/bin/pytest tests/test_section_types.py -q`; ImportError).
- [ ] **Step 4: Implementasikan.** `match_heading` membuang penomoran awal (`BAB <romawi|angka>`, `<angka>.`, `<romawi>.`, `<huruf>.`), merapikan spasi, dan menolak teks kosong atau lebih dari 90 karakter. Pola harus mencocokkan seluruh judul (bukan sub-kalimat) dengan jangkar awal dan akhir; judul dengan ekor kata tambahan tertentu ("dan saran", "penelitian") didaftar eksplisit.
- [ ] **Step 5: Jalankan, pastikan lolos, lalu ruff.**

### Task 2: Catatan baris terstruktur (DOCX, PDF, teks polos)

**Files:**
- Create: `app/engine/section_lines.py` (dataclass dan penggabung), `app/engine/docx_line_records.py`, `app/engine/pdf_line_records.py`
- Modify: `app/engine/file_text_extractor.py` (tambah `extract_structured_text`, `extract_text_from_file` memanggilnya dan mengembalikan `.text`)
- Test: `tests/section_fixtures.py` (pembangun fixture), `tests/test_section_lines.py`

**Interfaces:**
- Produces: `@dataclass(frozen=True) class LineRecord: start: int; end: int; text: str; size: float | None; bold: bool | None; is_table_row: bool; page: int | None; blank_before: bool`.
- Produces: `@dataclass(frozen=True) class StructuredText: text: str; lines: list[LineRecord]`.
- Produces: `def extract_structured_text(file_path: str, mime_type: str | None = None) -> StructuredText` dengan `.text` identik dengan hasil `extract_text_from_file` sebelum perubahan.
- Produces (fixture): `build_thesis_docx(path) -> dict[str, SectionType]` dan `build_thesis_pdf(path) -> dict[str, SectionType]` yang menulis skripsi sintetis lengkap (sampul, pengesahan, abstrak ID dan EN, kata pengantar, daftar isi bertitik-titik, daftar tabel, bab I sampai V dengan sub-judul bernomor, tabel dengan baris dan keterangan "Tabel 2.1", kalimat isi yang menyebut "Tabel 2.1 menunjukkan...", glosarium, daftar pustaka, lampiran) dan mengembalikan kunci jawaban: teks baris pembuka tiap bagian ke jenisnya, ditambah `ground_truth_line(text) -> SectionType`.

- [ ] **Step 1: Tulis tes yang gagal.** `test_docx_text_identical_to_legacy_extraction`: teks dari `extract_structured_text` pada fixture DOCX sama persis dengan keluaran lama (simpan salinan teks lama sebagai berkas emas di tes). `test_docx_records_carry_style_and_table_flags`: baris "BAB I PENDAHULUAN" memiliki `bold` atau `size` lebih besar dari median baris isi; baris tabel bertanda `is_table_row=True`. `test_pdf_records_have_font_size`: untuk fixture PDF, baris judul bab memiliki `size` lebih besar dari median isi. `test_offsets_point_into_text`: untuk semua `LineRecord`, `text[r.start:r.end].strip()` sama dengan `r.text`. `test_plain_text_records_have_no_font_info`: untuk `.txt`, `size` dan `bold` bernilai `None`.
- [ ] **Step 2: Jalankan, pastikan gagal.**
- [ ] **Step 3: DOCX.** `docx_line_records.py` menyusun `parts` dan `LineRecord` dalam satu lintasan yang sama dengan penggabungan `"\n\n"` agar offset persis; ukuran huruf diambil dari run pertama atau gaya paragraf (judul gaya Heading dianggap tebal); baris tabel dari `Table.rows` ditandai `is_table_row=True`.
- [ ] **Step 4: PDF.** `pdf_line_records.py`: per halaman, kelompokkan `page.extract_words(extra_attrs=["size","fontname"])` menjadi baris; cocokkan ke baris teks akhir (setelah `strip_repeated_headers_footers`) secara berurutan dengan kunci teks yang dinormalisasi; baris yang tak cocok tetap dicatat dengan `size=None`. Baris yang mengandung " | " hasil `format_pdf_page_with_tables` ditandai `is_table_row=True`.
- [ ] **Step 5: Teks polos dan cadangan.** Untuk `.txt` dan jalur cadangan, catatan dibuat dari pemisah baris dengan `size=None`, `bold=None`.
- [ ] **Step 6: Jalankan seluruh tes ekstraksi yang sudah ada** (`./venv/bin/pytest -q -k "extract or preprocess or document"`) untuk memastikan perilaku lama tidak berubah, lalu ruff.

### Task 3: Pendeteksi bagian

**Files:**
- Create: `app/engine/section_detector.py`, `app/engine/section_signals.py`
- Test: `tests/test_section_detector.py`, `tests/test_section_accuracy.py`

**Interfaces:**
- Consumes: `LineRecord`, `StructuredText`, `SectionType`, `match_heading`.
- Produces: `@dataclass(frozen=True) class SectionSpan: start: int; end: int; type: SectionType; confidence: float`.
- Produces: `@dataclass(frozen=True) class SectionMap: sections: list[SectionSpan]; blocks: list[SectionSpan]` (`sections` tidak saling tumpang tindih dan menutupi seluruh teks; `blocks` berisi judul bagian, baris tabel, keterangan tabel dan gambar).
- Produces: `def detect_sections(doc: StructuredText) -> SectionMap` dan `def label_at(smap: SectionMap, char_pos: int) -> tuple[SectionType, float]` (blok lebih dulu, lalu bagian, kalau tidak ada `UMUM`).
- Produces (di `section_signals.py`): `is_toc_entry(text: str) -> bool`, `is_table_caption(text: str) -> bool`, `is_figure_caption(text: str) -> bool`, `looks_like_reference(text: str) -> bool`, `heading_evidence(rec: LineRecord, body_size: float | None) -> float`.

- [ ] **Step 1: Tes sinyal.** `test_is_toc_entry`: `"BAB I PENDAHULUAN ........ 1"`, `"1.1 Latar Belakang 3"`, `"Daftar Isi ii"` -> `True`; `"BAB I PENDAHULUAN"` -> `False`. `test_is_table_caption`: `"Tabel 2.1 Hasil uji"`, `"Table 3. Results"` -> `True`; `"Tabel 2.1 menunjukkan bahwa nilai rata-rata meningkat."` -> `False` (keterangan hanya bila pendek dan tidak diakhiri kalimat berverba). `test_looks_like_reference`: `"Smith, J. (2020). Judul artikel. Jurnal, 3(2), 1-10."` -> `True`.
- [ ] **Step 2: Tes pendeteksi pada fixture DOCX dan PDF.** Untuk tiap berkas, `label_at` pada awal tiap bagian di kunci jawaban sama dengan jenis yang benar; baris daftar isi berlabel `DAFTAR_ISI` dan bukan `PENDAHULUAN`; baris tabel berlabel `TABEL_ISI`; keterangan tabel `TABEL_KETERANGAN`; kalimat isi "Tabel 2.1 menunjukkan..." mengikuti bagian induknya; sub-judul bernomor (`1.1 Latar Belakang`) berlabel `JUDUL_BAGIAN` namun kalimat di bawahnya mengikuti bab induk.
- [ ] **Step 3: Tes kasus sulit.** `test_no_headings_everything_umum`: teks polos tanpa judul menghasilkan semua `UMUM` dan tidak melempar galat. `test_english_document`: fixture Inggris (ABSTRACT, Introduction, Methods, Results and Discussion, Conclusion, References) terdeteksi benar. `test_body_sentence_with_section_word_is_not_heading`. `test_cover_before_first_heading_on_page_one`: teks sebelum judul pertama pada halaman 1 berlabel `COVER` hanya bila pendek dan tanpa kalimat berverba; selain itu `UMUM`. `test_toc_does_not_open_new_chapters`: setelah `DAFTAR ISI`, baris berhalaman tidak mengubah bagian; bagian berakhir saat judul tanpa nomor halaman muncul.
- [ ] **Step 4: Tes akurasi (pintu mutu).** `test_section_accuracy_gate`: dari fixture DOCX dan PDF, hitung kecocokan label per baris terhadap `ground_truth_line`; tegaskan akurasi per jenis bagian di atas 0,97 dan tidak ada baris isi bertipe salah yang berlabel `REFUSED` (pelanggaran ini lebih serius daripada salah label biasa). Cetak tabel akurasi per jenis bila gagal.
- [ ] **Step 5: Jalankan, pastikan gagal.**
- [ ] **Step 6: Implementasikan.** Algoritma: (a) tandai baris tabel dan keterangan; (b) kandidat judul = `match_heading` cocok dan bukan `is_toc_entry` dan (`heading_evidence` >= 0,5 atau baris berdiri sendiri dengan baris kosong sebelumnya); `heading_evidence` memakai rasio `size` terhadap median isi, `bold`, dan huruf kapital semua; bila `size` dan `bold` bernilai `None` (teks polos), cukup syarat berdiri sendiri; (c) judul beruntun membentuk bagian, bagian berakhir di judul tingkat atas berikutnya; (d) sub-judul bernomor (`\d+\.\d+`) menjadi blok `JUDUL_BAGIAN` tanpa memulai bagian baru; (e) `DAFTAR_ISI`, `DAFTAR_TABEL`, `DAFTAR_GAMBAR` bertahan selama baris adalah entri bernomor halaman; (f) `DAFTAR_PUSTAKA` berlaku sampai `LAMPIRAN` atau akhir, dengan `looks_like_reference` sebagai penguat bila judul tidak terdeteksi; (g) keyakinan: 1,0 untuk judul dengan bukti huruf, 0,7 untuk judul hanya dari pola, dan tanpa bukti kembali ke `UMUM`.
- [ ] **Step 7: Jalankan, pastikan lolos, lalu ruff.** Jika pintu mutu gagal, perbaiki aturan, bukan melonggarkan ambang.

### Task 4: Penyimpanan peta bagian (berkas samping)

**Files:**
- Create: `app/services/section_map_store.py`
- Modify: `app/services/text_cache.py` (`delete_cached_text` ikut menghapus berkas samping)
- Test: `tests/test_section_map_store.py`

**Interfaces:**
- Consumes: `SectionMap`, `extract_structured_text`, `detect_sections`, `cache_path_for`.
- Produces: `def section_path_for(doc_id) -> Path` (`<UPLOAD_DIR>/<doc_id>.sections.json`), `def write_section_map(doc_id, smap: SectionMap, text: str) -> None`, `def read_section_map(doc_id, text: str) -> SectionMap | None` (mengembalikan `None` bila berkas tak ada atau `sha256` teks tidak cocok), `def get_or_build_section_map(doc_id, file_path: str, mime_type: str | None) -> SectionMap` (tidak pernah melempar galat; gagal berarti `SectionMap([], [])`).

- [ ] **Step 1: Tes.** `test_roundtrip_and_hash_mismatch_returns_none`; `test_get_or_build_creates_sidecar_for_old_audit`; `test_delete_cached_text_removes_sections_sidecar` (memanggil `delete_cached_text(doc_id)` dan menegaskan kedua berkas hilang); `test_get_or_build_never_raises_on_corrupt_file` (berkas PDF rusak menghasilkan peta kosong); izin berkas `0o600`.
- [ ] **Step 2: Jalankan, pastikan gagal.**
- [ ] **Step 3: Implementasikan** menulis JSON dengan `sha256` teks, versi skema, dan daftar rentang; izin 0o600; `delete_cached_text` memanggil penghapusan berkas samping dengan `contextlib.suppress(OSError)`.
- [ ] **Step 4: Jalankan, pastikan lolos, ruff.**

### Task 5: Bangun peta saat audit

**Files:**
- Modify: `app/workers/tasks.py` (setelah `write_cached_text`, panggil pembangun peta dalam `try` yang menelan galat)
- Test: `tests/test_section_map_in_audit.py`

**Interfaces:**
- Consumes: `extract_structured_text`, `write_section_map`.
- Produces: tidak ada API baru; audit menulis `<doc_id>.sections.json` bila berhasil.

- [ ] **Step 1: Tes.** Dengan `execute_audit_pipeline` yang dipatch seperti di `tests/test_irisan1_2.py`, berkas samping ada setelah audit berhasil; bila `detect_sections` melempar galat, audit tetap `SUCCESS` dan berkas samping tidak ada.
- [ ] **Step 2: Jalankan, pastikan gagal.**
- [ ] **Step 3: Implementasikan.** Pakai `extract_structured_text` hanya sekali untuk teks dan peta (hindari ekstraksi ganda): ubah `_extract_document_text` agar mengembalikan `StructuredText` dan turunkan `doc_text` dari `.text`.
- [ ] **Step 4: Jalankan seluruh `tests/test_irisan1_2.py` dan tes pekerja, ruff.**

### Task 6: Profil bagian dan pembangun konteks

**Files:**
- Create: `app/services/section_profiles.py`, `app/services/paraphrase_context.py`
- Test: `tests/test_section_profiles.py`, `tests/test_paraphrase_context.py`

**Interfaces:**
- Consumes: `SectionMap`, `label_at`, `SectionType`, `REFUSED`.
- Produces: `PROFILES: dict[SectionType, SectionProfile]` dengan `SectionProfile(name: str, rules: str, refuse_message: str | None)`; `def profile_for(t: SectionType) -> SectionProfile`.
- Produces: `@dataclass(frozen=True) class ParaphraseContext: section: SectionType; section_name: str; position_note: str; before: str; after: str; rules: str; confident: bool`.
- Produces: `def build_context(smap: SectionMap, text: str, start_char: int, end_char: int, window: int = 600) -> ParaphraseContext`.

- [ ] **Step 1: Tes profil.** Semua jenis di `REFUSED` punya `refuse_message` tak kosong dan berbahasa Indonesia; `TABEL_ISI` memberi pesan "Isi tabel belum dapat diubah" (perubahan sel tabel adalah pekerjaan terpisah); semua jenis lain punya `rules` tak kosong; abstrak memuat kata "tanpa menambah fakta" dan "urutan"; tidak ada emoji.
- [ ] **Step 2: Tes konteks.** `test_before_after_stay_inside_same_section`: konteks tidak melewati batas bagian dan memakai paling banyak 600 karakter di tiap sisi; `test_position_note_reports_order`: catatan seperti "kalimat ke-3 dari 8 pada bagian ini" dihitung dari kalimat di bagian; `test_low_confidence_falls_back_to_generic`: keyakinan di bawah 0,7 memakai profil `UMUM` dan `confident=False`; `test_empty_map_gives_generic_context`.
- [ ] **Step 3: Jalankan, pastikan gagal.**
- [ ] **Step 4: Implementasikan.** Profil ditulis ringkas per jenis (abstrak, kata pengantar, pendahuluan, tinjauan pustaka, metode, hasil dan pembahasan, kesimpulan, glosarium, lampiran, umum). Peran kalimat dalam bagian (awal, tengah, akhir) dihitung dari urutan sentence dalam rentang bagian.
- [ ] **Step 5: Jalankan, pastikan lolos, ruff.**

### Task 7: Prompt dan endpoint

**Files:**
- Modify: `app/services/paraphrase_prompt.py` (parameter `context: ParaphraseContext | None = None`), `app/services/assistant_service.py` (teruskan `context`), `app/api/v1/chat_paraphrase.py` (muat peta lewat `asyncio.to_thread(get_or_build_section_map, ...)`, bangun konteks, tolak bila `profile.refuse_message`)
- Create: `app/services/paraphrase_section_loader.py` (`async def load_paraphrase_context(db, sentence) -> ParaphraseContext | None`, mengambil `Document` lewat `AuditTask.document_id`)
- Test: `tests/test_paraphrase_section_prompt.py`, `tests/test_paraphrase_section_endpoint.py`

**Interfaces:**
- Consumes: `ParaphraseContext`, `build_context`, `profile_for`, `get_or_build_section_map`.
- Produces: `build_paraphrase_prompt(original_text, mode, avoid_texts=None, reinforce_language=False, context=None) -> str`; `AssistantService.generate_paraphrase_variations(..., context=None)`.

- [ ] **Step 1: Tes prompt.** Dengan konteks abstrak, prompt memuat "BAGIAN: Abstrak", "KONTEKS SEBELUM (baca-saja", "KONTEKS SESUDAH (baca-saja", aturan abstrak, dan instruksi "hanya kalimat target yang ditulis ulang"; tanpa konteks, prompt identik dengan perilaku sekarang (tes lama tetap lolos).
- [ ] **Step 2: Tes endpoint.** Kalimat di `DAFTAR_PUSTAKA` atau `TABEL_ISI` menghasilkan 422 dengan pesan penolakan dan kuota tidak dipotong (tidak ada `charge_ai_usage`); kalimat abstrak memanggil LLM dengan prompt berisi label bagian; peta tidak tersedia menghasilkan parafrase seperti biasa dengan aturan umum.
- [ ] **Step 3: Jalankan, pastikan gagal.**
- [ ] **Step 4: Implementasikan.** Penolakan dilakukan sebelum `check_ai_quota_available` dan sebelum slot AI; konteks untuk mode PARAGRAPH dibangun dari kalimat target pertama dan terakhir dalam cakupan.
- [ ] **Step 5: Jalankan seluruh `pytest`, lalu ruff.**

### Task 8: Alat laporan dan uji pada naskah nyata

**Files:**
- Create: `scripts/section_report.py`
- Test: `tests/test_section_report.py`

**Interfaces:**
- Produces: `python scripts/section_report.py <berkas> [--lines]` mencetak kerangka bagian (jenis, rentang, keyakinan, 80 karakter pertama) dan, dengan `--lines`, label tiap baris, agar pengguna bisa memeriksa hasil pada naskah nyata.

- [ ] **Step 1: Tes.** Dijalankan pada fixture DOCX menghasilkan keluaran yang memuat "ABSTRAK", "PENDAHULUAN", "DAFTAR_PUSTAKA" dalam urutan benar dan kode keluar 0; berkas tak ada menghasilkan kode keluar tak nol dengan pesan jelas.
- [ ] **Step 2: Jalankan, pastikan gagal.**
- [ ] **Step 3: Implementasikan** memakai `extract_structured_text` dan `detect_sections`.
- [ ] **Step 4: Jalankan, pastikan lolos, ruff.**
- [ ] **Step 5: Uji nyata (dengan pengguna).** Jalankan alat pada naskah nyata pengguna (misalnya PDF yang sudah diunggah, diambil dari server), tampilkan kerangka ke pengguna, catat setiap bagian yang salah deteksi, tambahkan sebagai tes fixture, perbaiki aturan, ulangi sampai pengguna puas. Ukuran akurasi pada naskah nyata dilaporkan apa adanya.

## Di luar rencana ini

- Membuat isi tabel dapat diubah (menulis ulang sel tabel pada berkas kerja): pekerjaan terpisah. Rencana ini hanya mendeteksi dan menolak dengan pesan jelas.
- Analisis konteks lewat panggilan LLM terpisah dan contoh dari korpus: ditunda (lihat spec).
- Pemasangan ke server: setelah semua tes lolos dan pengguna menyetujui; periksa audit aktif dan beri tahu sebelum restart.

## Self-review

- Cakupan spec: pendeteksi (Task 3), penyimpanan dan hard-delete (Task 4), peta saat audit (Task 5), profil dan konteks (Task 6), prompt dan penolakan (Task 7), uji nyata (Task 8).
- Konsistensi nama: `SectionType`, `SectionSpan`, `SectionMap`, `LineRecord`, `StructuredText`, `ParaphraseContext`, `label_at`, `get_or_build_section_map` dipakai sama di semua tugas.
- Proporsi: rencana memuat tanda tangan, nama tes, dan nilai spesifik, tanpa badan fungsi, kecuali algoritma pendeteksi yang tidak ditentukan oleh tanda tangan.
