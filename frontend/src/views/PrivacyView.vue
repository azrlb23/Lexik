<script setup lang="ts">
import LegalDocument from "../components/legal/LegalDocument.vue";

const sections = [
  {
    title: "1. Perlindungan data pribadi",
    body: "Lexik hanya memproses data akun dan naskah yang Anda berikan, semata-mata untuk memeriksa dan memperbaiki tulisan Anda. Data tidak dipakai untuk tujuan lain.",
  },
  {
    title: "2. Naskah tidak masuk database pembanding",
    body: "Naskah yang Anda unggah bersifat rahasia dan tidak pernah dimasukkan ke database pembanding. Naskah Anda tidak akan dipakai untuk memeriksa tulisan pengguna lain.",
  },
  {
    title: "3. Penghapusan permanen",
    body: "Saat Anda menghapus naskah dari halaman Riwayat atau menghapus akun, berkas, laporan, dan riwayat parafrase yang terkait dihapus permanen dari server dan tidak dapat dipulihkan. Sertifikat dan kode QR naskah tersebut ikut tidak berlaku.",
  },
  {
    title: "4. Keamanan dan pembatasan akses",
    body: "Kata sandi disimpan dalam bentuk yang tidak dapat dibaca kembali dan komunikasi dilindungi enkripsi. Akun admin hanya memantau kondisi sistem: admin tidak dapat membuka isi naskah, laporan, atau percakapan Anda, dan tidak dapat mengubah data pengguna.",
  },
  {
    title: "5. Halaman verifikasi publik",
    body: "Halaman verifikasi sertifikat hanya menampilkan judul berkas, nama yang disamarkan (nama depan dan satu inisial), tanggal pemeriksaan, dan skor. Isi naskah tidak pernah ditampilkan.",
  },
  {
    title: "6. Pemroses pihak ketiga dan dasar hukum (UU PDP)",
    body: "Untuk menjalankan pemeriksaan plagiarisme web, evaluasi gaya bahasa, dan parafrase sesuai persetujuan Anda saat mengunggah atau memakai fitur AI (UU PDP No. 27/2022), potongan kalimat atau kueri penelusuran dapat dikirim secara terenkripsi ke pemroses pihak ketiga berikut: Google Gemini, DeepSeek, OpenRouter (jalur berbayar tanpa pelatihan publik), dan DuckDuckGo Search, serta Midtrans untuk pemrosesan pembayaran token.",
  },
];
</script>

<template>
  <LegalDocument
    title="Kebijakan Privasi Lexik"
    intro="Komitmen kami menjaga kerahasiaan naskah, identitas pengguna, dan kepastian penghapusan data Anda."
    updated="November 2026"
    :sections="sections"
    :related="{ to: '/ketentuan', label: 'Baca Ketentuan Layanan' }"
  />
</template>
