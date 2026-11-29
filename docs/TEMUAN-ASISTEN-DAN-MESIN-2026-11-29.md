# Temuan Pemindaian Asisten AI dan Mesin Pemeriksaan, 2026-11-29

Pemindaian ulang alur Asisten AI, pemeriksaan plagiarisme (Tier 1, 2, 4), dan deteksi pola AI (Tier 3), disertai pengukuran pada data nyata. Perbaikan yang sudah masuk ada di `docs/PERBAIKAN-KEAMANAN-2026-11-29.md`.

## 1. Metode pengukuran dan batasannya
- **Data:** korpus lokal (25.961 dokumen, kategori terbanyak pendidikan dan ilmu komputer), tulisan manusia diambil dari dokumen korpus utuh berbahasa Indonesia yang punctuation-nya dirapikan. Teks AI dibuat Gemini (8 paragraf bertopik pendidikan, sekitar 230 kata). Parafrase dibuat Gemini dari 90 kata pertama dokumen korpus (12 dokumen).
- **Cara:** mesin dijalankan langsung (Tier 1 dengan indeks korpus nyata, Tier 2 dengan pgvector, Tier 3 lokal dan dengan hakim LLM), lalu dihitung berapa kalimat yang terdeteksi atau salah ditandai.
- **Batasan:** sampel kecil (43 kalimat parafrase, 62 kalimat orisinal, 8 teks AI, 12 teks manusia untuk Tier 3 produksi), satu domain (pendidikan, bahasa Indonesia), pembanding manusia berupa abstrak jurnal yang belum tentu murni manusia, dan satu pembuat teks AI. Arah hasilnya kuat, angka pastinya perkiraan. Set evaluasi berlabel yang lebih besar tetap disarankan.

## 2. Hasil pengukuran

### Tier 1 (kata), ambang rasio sidik jari
| Ambang | Salinan persis | Parafrase | Kalimat orisinal salah tandai |
|---|---|---|---|
| 0,45 (lama) | 44/44 | 37/43 | 13/62 |
| 0,55 | 44/44 | 25/43 | 2/62 |
| **0,65 (kini)** | 44/44 | 9/43 | **0/62** |
| 0,75 | 44/44 | 3/43 | 0/62 |

Angka rasio mentah sebelum penyaring kata `has_lexical_evidence`; pada mesin penuh salah-tandai kandidat baru pada ambang 0,45 adalah 5/62 dan pada 0,65 adalah 0/62.

### Tier 2 (makna), kosinus MiniLM dan skor cross-encoder bge
| Kosinus | Reranker | Parafrase terdeteksi | Orisinal salah tandai |
|---|---|---|---|
| 0,75 | 0,50 (kini) | 34/43 (79%) | 37/62 (60%) |
| 0,75 | 0,95 | 32/43 (74%) | 6/62 (10%) |
| 0,80 | 0,95 | 29/43 (67%) | 6/62 (10%) |
| 0,85 | 0,80 | 29/43 (67%) | 9/62 (15%) |
| 0,90 | 0,50 | 19/43 (44%) | 1/62 (2%) |

Pada mesin penuh, 32 dari 62 kalimat orisinal sedomain ditandai oranye (makna sama) pada pengaturan kini.

### Tier 3 (pola AI)
| | Skor lokal median | Dinilai AI (skor 35 ke atas) | Skor produksi (lokal + hakim LLM) median |
|---|---|---|---|
| Tulisan manusia | 47,1 | 80% (61/76) | 67,5 (9 dari 12 di atas 35) |
| Teks buatan Gemini | 57,1 | 100% (8/8) | 79,9 (terendah 75,0) |

Kalimat manusia yang ditandai kuning oleh aturan lokal: 34%. Sinyal terbanyak pada kalimat manusia: tiga frasa sejajar 7,2%, label titik dua 1,9%.

## 3. Temuan

### Mesin pemeriksaan
| ID | Temuan | Dampak | Status |
|---|---|---|---|
| M1 | Ambang Tier 1 (0,45) terlalu longgar setelah pencarian kandidat diperbaiki; regresi dari perbaikan N6 | Kalimat orisinal ditandai merah | Diperbaiki: `LEXICAL_MIN_RATIO=0,65` |
| M2 | Tier 2 salah-tandai 60% kalimat orisinal sedomain (reranker 0,5) | Skor makna dan jumlah sorotan oranye membengkak untuk penulis jujur | Terbuka: usul `RERANKER_THRESHOLD=0,95` (recall 74%, salah tandai 10%) |
| M3 | Deteksi AI Tier 3 salah kalibrasi: 80% tulisan manusia dinilai AI; produksi 9/12 di atas 35. Rumus burstiness `(σ-μ)/(σ+μ)` hampir selalu negatif untuk panjang kalimat sehingga selalu di bawah ambang 0,20 dan menambah skor dasar ke semua teks | Tuduhan keliru terhadap penulis manusia; T3 ikut masuk skor komposit (bobot 0,15) | Terbuka |
| M4 | Sinyal Tier 3 lemah umum di tulisan Indonesia manusia: `tidak hanya ... tetapi juga`, `hal ini menunjukkan bahwa`, kata baku seperti komprehensif, holistik, berkelanjutan, signifikansi, paradigma, tiga frasa sejajar | Penanda kuning pada kalimat biasa | Terbuka |
| M5 | Skor komposit mencampur plagiarisme dan pola AI (rumus `AGENTS.md`) | Teks manusia dengan T3 sekitar 60 menambah sekitar 9 poin "kemiripan" | Terbuka (keputusan produk) |
| M6 | Pemindaian web memeriksa paling banyak 120 kalimat (`WEB_SCAN_MAX_SENTENCES`) yang dipilih merata; hakim AI memakai sampel bertingkat maksimal 120 kalimat, dan untuk naskah panjang jalur funnel hanya 3 gelombang x 25 kalimat (75 kalimat). Catatan "X dari Y kalimat dipindai" tidak ditampilkan di laporan | Naskah panjang (ribuan kalimat) hanya sebagian kecil diperiksa ke web, tanpa pemberitahuan | Terbuka |
| M7 | Segmentasi kalimat gagal pada teks tanpa spasi setelah titik (".Terutama", " ,"): 103 potongan korpus menjadi 103 kalimat | Deteksi tingkat kalimat melemah pada naskah dengan salah ketik tanda baca | Terbuka |
| M8 | Label merah "kecocokan leksikal langsung" dipakai untuk semua kecocokan Tier 1, sedangkan `AGENTS.md` menetapkan merah dari 80% | Label tidak sesuai kekuatan kecocokan | Terbuka (ambang kini 0,65, bisa dinaikkan lewat pengaturan) |
| M9 | Sidik jari berupa 5 huruf berurutan sangat tidak spesifik (spesifikasi k=5) | Butuh pemilihan kandidat berbobot dan ambang tinggi agar presisi; unigram kata lebih tajam | Saran |

### Privasi
| ID | Temuan | Status |
|---|---|---|
| V1 | Kalimat naskah dikirim ke pihak ketiga: sampai 120 kalimat ke Gemini (pemindaian web dan hakim AI), dan 8 kata isi pertama tiap kalimat ke DuckDuckGo, OpenAlex, Crossref, dan Semantic Scholar sebagai kueri; model gratis OpenRouter/DeepSeek bisa menerima kalimat saat Gemini gagal. Halaman Privasi tidak menyebut hal ini | Terbuka: ungkapkan di Privasi dan pertimbangkan opsi mematikan pemindaian web per pengguna |

### Asisten AI
| ID | Temuan | Dampak | Status |
|---|---|---|---|
| A1 | Konteks hanya 6 kalimat paling relevan per naskah | Pertanyaan menyeluruh (ringkas naskah, kesimpulan umum) dijawab dari potongan sempit | Saran: mode ringkas dengan sampel merata |
| A2 | Tanpa audit, tiap pesan mengekstrak dan menyegmentasi ulang naskah dari disk lewat subprocess dan menghitung embedding tanpa cache | Lambat dan boros CPU pada percakapan panjang | Saran: simpan kalimat dan embedding per naskah |
| A3 | Variasi parafrase hanya diberi `predicted_score` terhadap kalimat asli, bukan terhadap sumber yang cocok | Pengguna memakai kuota, memilih variasi, lalu "Pakai" ditolak periksa ulang karena masih mirip sumber | Saran: saring atau tandai variasi terhadap sumber saat dibuat |
| A4 | Asisten sitasi bisa mengarang rujukan dan keluarannya tidak diverifikasi | Daftar pustaka palsu bisa masuk naskah | Saran: instruksi larang mengarang plus verifikasi Crossref pada keluaran |
| A5 | Periksa ulang "Pakai" butuh 5 sampai 25 detik tanpa indikator kemajuan selain teks tombol; modal Prioritas memproses berurutan | Terasa macet | Saran: progres dan antrean |
| A6 | Sesi tidak punya batas jumlah pesan, retensi, atau paginasi daftar (50 terakhir); jawaban tidak menunjukkan kutipan naskah yang dipakai | Riwayat membengkak, jawaban sulit diverifikasi | Saran |
| A7 | `preferred_engine` dan `task_mode` teks bebas | Rendah (jatuh ke bawaan) | Saran: batasi enum |

## 4. Perubahan kode pada putaran ini
- `LEXICAL_MIN_RATIO` (0,65) dan `LEXICAL_MIN_HASHES` (4) di `core/config.py`, dipakai `engine/tier1_lexical.py`, dan tercantum di `.env.example`. Tes `test_tc_sec_12` disesuaikan karena ia menguji "tanpa lantai 70%", bukan ambangnya.
- Tidak ada perubahan lain: temuan M2 sampai M9, V1, dan A1 sampai A7 menunggu keputusan karena mengubah perilaku skor atau kebijakan privasi.

## 5. Saran urutan
1. M2 (`RERANKER_THRESHOLD`), karena paling berdampak pada keadilan skor dan hanya satu pengaturan.
2. V1 (privasi), karena menyangkut janji kepada pengguna.
3. M3 dan M4 (kalibrasi Tier 3, tampilkan sebagai indikasi bukan vonis), lalu M5.
4. M6 (tampilkan cakupan pemindaian web), M7 (segmentasi), A3 (saring variasi).
5. Bangun set evaluasi berlabel dan skrip ukur yang bisa diulang agar setiap ambang punya angka.
