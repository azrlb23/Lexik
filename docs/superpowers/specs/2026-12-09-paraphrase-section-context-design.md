# Parafrase Sadar Bagian Dokumen: Rancangan

Tanggal: 2026-12-09. Status: menunggu persetujuan pengguna.

## Maksud dan alasan

Parafrase hari ini hanya mengirim satu kalimat (mode SENTENCE) atau lima kalimat yang ikut ditulis ulang (mode PARAGRAPH) ke LLM. LLM tidak tahu kalimat itu berada di bagian apa dan apa isi sekitarnya, sehingga ia mengarang pembuka ("Sebagai contoh...") atau mengubah peran kalimat. Tujuannya: sebelum parafrase, sistem mengetahui bagian dokumen tempat kalimat berada dan mengirim konteks tertulis eksplisit ke LLM, dengan aturan penulisan yang sesuai jenis bagian. Berlaku untuk seluruh dokumen, bukan hanya abstrak.

## Tujuan

- Setiap kalimat yang diparafrase membawa: label bagian, peran kalimat dalam bagian, teks sekitar sebagai konteks baca-saja, dan aturan jenis bagian.
- Semua bagian utama punya aturan sendiri sejak rilis pertama: abstrak, pendahuluan, tinjauan pustaka, metode, hasil dan pembahasan, kesimpulan. Bagian lain memakai aturan umum.
- Bagian yang tidak layak diparafrase (sampul, lembar pengesahan, daftar isi, daftar pustaka, judul bagian) ditolak dengan pesan jelas.
- Tidak menambah panggilan LLM, kuota, atau waktu tunggu yang berarti.

## Bukan tujuan

- Tidak ada panggilan LLM terpisah untuk analisis konteks.
- Tidak memakai contoh teks dari korpus di prompt (risiko LLM menyalin dan skor kemiripan naik).
- Tidak memasang model tata letak berat (Docling, LayoutLMv3), karena memori server terbatas.
- Tidak mengubah skema database.

## Hal yang membuat ini gagal walau tampak jalan

- Label bagian salah lalu menyesatkan parafrase. Karena itu label hanya dipakai bila yakin; bila ragu, aturan umum.
- Teks konteks ikut ditulis ulang oleh LLM. Konteks harus ditandai baca-saja dan hanya kalimat target yang diganti.
- Berkas samping label tertinggal setelah naskah dihapus (melanggar UU PDP dan invarian hard-delete).

## Pendekatan yang dipertimbangkan

- A (dipilih): profil aturan per bagian + blok konteks, satu panggilan LLM. Murah, bisa dijelaskan, mudah diperbaiki.
- B: A ditambah panggilan LLM analisis terpisah. Lebih kaya tetapi menambah waktu, kuota, dan risiko analisis salah. Ditunda, dipertimbangkan bila A belum cukup.
- C: A ditambah contoh abstrak nyata dari korpus. Ditunda karena risiko penyalinan.

## Rancangan

1. **Pendeteksi bagian** (`section_detector`): menghasilkan daftar rentang karakter (`start_char`, `end_char`, jenis bagian, keyakinan) untuk satu naskah.
   - PDF: ukuran dan ketebalan huruf lewat PyMuPDF (sudah terpasang) untuk menemukan judul bagian, digabung aturan pola (ABSTRAK, DAFTAR ISI, BAB I, DAFTAR PUSTAKA, dan padanan Inggris).
   - DOCX: gaya Heading 1/2/3 (sudah dibaca ekstraktor) digabung aturan pola yang sama.
   - Cadangan untuk berkas tanpa struktur: aturan pola pada teks polos dan posisi relatif (awal naskah = sampul dan abstrak).
   - Kalimat yang tidak masuk rentang yakin mendapat jenis `UMUM`.
2. **Penyimpanan**: peta bagian disimpan sebagai berkas JSON samping di samping teks cache (`text_cache`), dibuat saat audit. Dihapus bersama teks cache pada hard-delete naskah.
3. **Profil bagian** (`section_profiles`): kamus jenis bagian ke aturan tertulis, ringkas, dalam bahasa Indonesia. Contoh abstrak: jaga urutan latar, tujuan, metode, hasil; jangan menambah fakta atau angka; pertahankan istilah teknis; jaga kala; jangan mengarang kalimat pembuka. Bagian tidak layak diparafrase ditandai `TOLAK` dengan pesan.
4. **Pembangun konteks** (`paraphrase_context`): untuk kalimat target, mengambil label, urutan kalimat dalam bagian (misalnya ke-3 dari 8, peran awal, tengah, atau akhir), serta kalimat sebelum dan sesudah dalam bagian yang sama (batas karakter tetap), ditandai baca-saja.
5. **Prompt**: `build_paraphrase_prompt` menerima blok konteks dan aturan bagian. Penguncian bahasa yang sudah ada tetap. Instruksi: hanya kalimat target yang diparafrase; konteks tidak boleh disalin atau ditulis ulang.
6. **Titik sambung**: `chat_paraphrase` memuat peta bagian naskah, membangun konteks, lalu memanggil `AssistantService.generate_paraphrase_variations` dengan parameter konteks baru (opsional, bawaan kosong agar jalur lain tidak berubah).
7. **Bagian TOLAK**: endpoint mengembalikan 422 dengan pesan, kuota tidak dipotong.

## Kendala

- Berkas kode maksimal 150 baris dan satu tanggung jawab; tanpa emoji.
- Tidak ada dependensi baru dan tidak ada migrasi.
- Server 7,75 GB: tidak boleh menambah model ke memori.
- Pendeteksi berjalan saat audit; ia tidak boleh membuat audit gagal (kesalahan berarti tanpa peta, bukan galat).

## Pengujian dan ukuran keberhasilan

- Tes unit untuk pendeteksi (PDF dan DOCX sintetis dan teks polos), profil, pembangun konteks, dan prompt.
- Tes hard-delete memastikan berkas samping ikut terhapus.
- Uji nyata pada beberapa skripsi dari pengguna: bagian terdeteksi benar, parafrase abstrak tidak mengarang pembuka, bagian TOLAK ditolak.
- Akurasi pendeteksi belum diukur. Targetnya diputuskan setelah uji nyata.

## Diserahkan kepada pelaksana

Daftar kata kunci judul bagian, batas karakter konteks, ambang keyakinan, dan teks pesan penolakan. Keputusan saya (dapat dikoreksi): batas konteks sekitar 600 karakter sebelum dan sesudah; ambang keyakinan dipilih dari uji nyata.
