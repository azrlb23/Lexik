# Perubahan Asisten AI, 2026-11-29

Keputusan pengguna: mode EYD menjadi saran gaya, kutipan bisa diklik ke ruang kerja, rujukan yang belum terverifikasi ditandai dengan opsi hapus, batas konteks diperluas untuk pertanyaan seperti "tampilkan bagian yang di-highlight", dan RAG dijelaskan.

## 1. Perubahan dan efeknya
| Perubahan | Bagian yang tersentuh | Efek |
|---|---|---|
| **Daftar sorotan tanpa AI.** Pertanyaan yang meminta bagian disorot dijawab dari laporan audit terakhir: legenda warna, jumlah per warna, hingga 60 kalimat (25 merah, 25 oranye, 20 kuning, 10 hijau) lengkap dengan alasan, sumber, dan kemiripan. | `services/chat_highlights.py`, `chat_turn.py`, `api/v1/chat.py` | Jawaban lengkap dan akurat (tidak bergantung panjang jawaban AI), tidak memotong kuota karena tidak memakai AI. Sisa di atas batas dirujuk ke ruang kerja. |
| **Kutipan bernomor yang bisa diklik.** Kutipan naskah diberi `[S#]`, jawaban wajib memakainya, dan hanya yang dirujuk disimpan. Penanda `[S#]` dan `[H#]` menjadi tautan ke `/audits/{id}?sentence={id}`. | `chat_cited_context.py`, `chat_prompt.py`, `ChatSpans.vue`, `useSentenceDeepLink.ts` | Jawaban bisa diperiksa. Ruang kerja membuka dan menyorot kalimat itu. Naskah tanpa hasil audit tetap bernomor tetapi tidak bisa ditautkan. Tersimpan di `chat_messages.suggested_options` (tanpa perubahan skema) sehingga tampil lagi di riwayat. |
| **Konteks diperluas.** Pertanyaan umum memakai 8 kalimat (sebelumnya 6). Pertanyaan ringkasan ("ringkas", "rangkum", "intisari") memakai 24 kalimat yang tersebar merata dari awal sampai akhir, tanpa embedding. | `chat_cited_context.py` | Ringkasan naskah tidak lagi berasal dari 6 kalimat paling cocok saja. |
| **Batas keluaran eksplisit.** `LLM_MAX_OUTPUT_TOKENS` (6000) diterapkan pada Gemini, DeepSeek/OpenRouter, dan Ollama. | `core/config.py`, `llm/*_client.py` | Jawaban panjang tidak lagi bergantung pada bawaan tiap penyedia. Konteks tetap dibatasi sistem, bukan mesin. |
| **Verifikasi rujukan pada jawaban.** Jawaban mode sitasi atau yang memuat DOI diperiksa ke Crossref/OpenAlex; tiap rujukan diberi status Terverifikasi, Belum terverifikasi, atau Belum bisa dicek, dengan tombol "Hapus dari jawaban" untuk yang belum terverifikasi. | `chat_references.py`, `api/v1/chat_messages.py`, `ReferenceStatus.vue` | Rujukan karangan tidak lagi tampil sebagai fakta. Penghapusan tersimpan (isi pesan dan daftar rujukan diperbarui). Menambah paling lama 10 detik pada jawaban sitasi. |
| **Variasi parafrase disaring terhadap sumber.** Sumber yang cocok pada kalimat dimasukkan ke prompt ("jauhi susunan sumber ini"), lalu tiap variasi dihitung tumpang tindihnya; yang masih mirip ditandai, diurutkan terakhir, dan tombol "Pakai" dinonaktifkan. | `paraphrase_sources.py`, `paraphrase_prompt.py`, `ParaphrasePanel.vue`, `PriorityFixModal.vue` | Pengguna tidak lagi menunggu periksa ulang 5 sampai 25 detik untuk variasi yang pasti ditolak. |
| **Mode EYD menjadi saran gaya.** Instruksi: "beri SARAN, bukan vonis ejaan resmi", format Sebelum, Sesudah, alasan, ditutup pengingat. Aksi cepat "Saran gaya & kalimat efektif". Kata kunci ejaan tetap diarahkan ke mode ini. | `chat_prompt.py`, `QuickActions.vue` | Klaim "pemeriksaan EYD Edisi V" dihapus karena LLM tidak andal untuk itu. |
| **Aksi cepat baru** "Tampilkan & jelaskan bagian yang disorot". | `QuickActions.vue` | Jalan pintas ke daftar sorotan. |

Tidak ada perubahan skema. Tes: `backend/tests/test_assistant_round3.py` (9 tes) dan tes chat yang disesuaikan.

## 2. RAG: apa itu, apa yang sudah ada, apa yang bisa ditambah
RAG (Retrieval-Augmented Generation) berarti model tidak menjawab dari ingatannya saja: sistem lebih dulu mengambil potongan teks yang relevan dari data kita (retrieval), memasukkannya ke prompt, lalu model menjawab berdasarkan potongan itu (generation).

**Asisten kita sudah RAG versi sederhana:** pertanyaan pengguna diubah menjadi embedding MiniLM, dibandingkan dengan kalimat naskah, 8 kalimat teratas dimasukkan ke prompt bersama ringkasan laporan audit, lalu LLM menjawab. Langkah baru hari ini menambah dua sifat RAG yang matang: penanda kutipan `[S#]` (jawaban bisa ditelusuri ke sumbernya) dan penarikan data terstruktur untuk sorotan (diambil dengan kueri, bukan pencarian makna).

**Yang membedakan dengan RAG penuh, dan nilainya untuk produk ini:**
| Teknik RAG | Keadaan sekarang | Nilai untuk kita | Biaya |
|---|---|---|---|
| Indeks embedding tersimpan per naskah | Embedding dihitung ulang setiap pesan | Cepat dan hemat CPU pada percakapan panjang | Perlu tabel atau kolom vektor baru (perubahan skema, perlu persetujuan) |
| Pencarian hibrida (kata kunci BM25 + makna) | Pra-saring kata lalu MiniLM | Menangkap istilah teknis dan nama yang makna-embedding lewatkan | Sedang |
| Reranker pada hasil pencarian | Reranker bge sudah dimuat untuk Tier 2, belum dipakai di Asisten | Kutipan lebih tepat | Rendah (memakai komponen yang ada) |
| Penulisan ulang pertanyaan memakai riwayat | Tidak ada ("jelaskan yang nomor 3" bergantung 6 pesan terakhir) | Pertanyaan lanjutan lebih akurat | Rendah |
| Ringkasan berjenjang untuk naskah panjang | Sampel merata 24 kalimat | Gambaran naskah ratusan halaman | Sedang, memakai LLM |
| Pemeriksa landasan jawaban (apakah klaim didukung kutipan) | Hanya penanda [S#] dan verifikasi rujukan | Mengurangi halusinasi | Sedang |

**Catatan jujur:** RAG tidak otomatis menghilangkan halusinasi. Ia hanya mengganti "menebak dari ingatan" dengan "menjawab dari kutipan"; model tetap bisa salah menafsirkan kutipan. Karena itu kutipan yang bisa diklik dan verifikasi rujukan sama pentingnya dengan retrieval itu sendiri. Untuk data terstruktur seperti sorotan, RAG semantik justru tidak diperlukan: kueri langsung lebih akurat.

**Usul bertahap:** (A, selesai) kutipan bernomor, sorotan terstruktur, konteks ringkasan. (B, tanpa skema) reranker bge pada kutipan dan penulisan ulang pertanyaan dengan riwayat. (C, perlu persetujuan skema) indeks embedding per naskah dan pencarian hibrida. (D) set evaluasi pertanyaan berlabel untuk mengukur akurasi jawaban sebelum dan sesudah tiap tahap.

## 3. Penerapan RAG bertahap (lanjutan, disetujui pengguna termasuk perubahan skema)

### Tahap 1: pencarian hibrida dan reranker
- **Komponen:** `engine/hybrid_retriever.py` (BM25 dengan pemotongan imbuhan ringan bahasa Indonesia, kemiripan makna, penggabungan Reciprocal Rank Fusion, reranker cross-encoder bge opsional) dan `services/chat_retrieval.py` (pemakaian per naskah, cache indeks dalam memori).
- **Pertanyaan lanjutan:** pertanyaan pendek atau yang merujuk pembicaraan ("kenapa itu?", "bagaimana dengan nomor 2") digabung dengan pertanyaan pengguna sebelumnya sebelum dicari (`contextualize_query`).
- **Hasil ukur** (`backend/scripts/eval_retrieval.py`, 40 pertanyaan pada 4 naskah akun uji, rata-rata 202 kalimat per naskah; pertanyaan dibuat model lokal qwen2.5 dengan kata-kata berbeda dari kalimat emas):

| Metode | hit@1 | hit@3 | hit@8 | MRR | Waktu per pertanyaan |
|---|---|---|---|---|---|
| Makna saja (cara sebelumnya) | 45% | 62% | 80% | 0,57 | 3 ms |
| Kata kunci BM25 | 60% | 70% | 80% | 0,67 | 0 ms |
| Hibrida (RRF) | 52% | 68% | 88% | 0,63 | 2 ms |
| **Hibrida + reranker (dipakai)** | **70%** | **80%** | **90%** | **0,77** | 1,3 detik |

  Reranker menambah sekitar 1,3 detik, kecil dibanding waktu jawab LLM, dan menaikkan kalimat yang tepat di urutan pertama dari 45% menjadi 70%. Tidak ada ambang buang skor (`MIN_RERANK = None`): delapan kalimat teratas selalu diberikan agar jawaban tidak kehilangan konteks; bila naskah tidak memuat jawabannya, instruksi meminta model mengatakan terus terang.
- **Batasan ukur:** pertanyaan sintetis, satu akun, naskah teknis (SRS/SDD). Ulangi dengan `--engine gemini` atau naskah lain untuk konfirmasi.

### Tahap 2: rujukan lanjutan menjadi fokus
- "Jelaskan H3", "nomor 5", atau "[S2]" dicocokkan dengan kutipan pada jawaban asisten terakhir (`services/chat_followup.py`, `last_assistant_citations`). Kalimat pertama yang dirujuk menjadi kalimat fokus (dengan kalimat sekitarnya), dan semua kalimat yang dirujuk (maksimal 5) ikut masuk konteks.
- Rujukan lanjutan didahulukan dari jalur daftar sorotan, sehingga "jelaskan sorotan nomor 3" dijawab sebagai penjelasan, bukan daftar ulang.

### Tahap 3: indeks embedding tersimpan
- **Skema (disetujui):** `audit_sentences.embedding vector(384)` (migrasi `0010_audit_sentence_embedding`, juga di `db/init/02_schema_ddl.sql` dan `docs/DATABASE_SCHEMA.md`). Kolom dimuat secara *deferred* sehingga kueri laporan biasa tidak membawa vektor.
- **Pengisian:** worker mengindeks kalimat setelah audit selesai (`index_task_sentences_sync`); audit lama diisi otomatis pada chat pertama (`ensure_task_embeddings`). Kalimat yang diganti lewat "Pakai" dikosongkan vektornya dan dihitung ulang pada chat berikutnya.
- **Pencarian:** bagian makna dijalankan di pgvector per naskah (filter `audit_task_id`, urut jarak kosinus, tanpa HNSW karena maksimal ribuan baris per naskah); bagian kata kunci di Python. Naskah yang belum diaudit memakai indeks dalam memori dengan cache.
- **Privasi:** vektor berada di baris kalimat naskah pengguna, ikut terhapus permanen bersama naskah, dan tidak pernah masuk korpus pembanding.

### Tahap 4: evaluasi dan tampilan
- Skrip ukur yang bisa diulang: `backend/scripts/eval_retrieval.py` (data tetap di mesin lokal, tidak diekspor).
- Di bawah setiap jawaban ada "Lihat N sumber dari naskah" (`CitationList.vue`) berisi kutipan yang dipakai beserta tombol "Buka" ke ruang kerja.
