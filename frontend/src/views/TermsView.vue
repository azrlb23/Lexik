<script setup lang="ts">
import LegalDocument from "../components/legal/LegalDocument.vue";

const sections = [
  {
    title: "1. Model 3-Role SaaS (FREE, PREMIUM, ADMIN)",
    body: "Akun FREE memperoleh 5 Token gratis dan 3x kuota trial Parafrase AI dengan batas unggah hingga 2.500 kata per dokumen serta laporan view-only di peramban. Akun PREMIUM aktif otomatis setelah transaksi berhasil, mendukung naskah hingga 15 MB, unduhan sertifikat PDF ber-QR Code, dan Parafrase AI penuh. Peran ADMIN murni bertugas memantau operasional secara read-only.",
  },
  {
    title: "2. Skema Token & Token Cap",
    body: "Biaya audit naskah dihitung dengan rumus min(5, ceil(Jumlah Kata / 2.500)) Token, sehingga naskah panjang seperti skripsi atau tesis dikenai batas maksimal 5 Token per audit. Setelah kuota trial habis, 1 Token bernilai 10x interaksi parafrase kalimat atau paragraf.",
  },
  {
    title: "3. Transaksi Pembayaran Midtrans Snap",
    body: "Pembelian token tersedia secara satuan (Rp 2.000/token, minimal 5 Token) maupun paket bundling (Starter 15 Token, Skripsi Pro 50 Token, Riset Intensif 150 Token) melalui Midtrans Snap. Penambahan saldo token dan aktivasi status PREMIUM diproses otomatis dan atomik setelah notifikasi webhook berstatus settlement atau capture terverifikasi.",
  },
  {
    title: "4. Sifat Probabilistik Deteksi AI",
    body: "Analisis kesamaan dan deteksi pola penulisan AI (termasuk sinyal struktural WP:AISIGNS dan penyaringan Two-Stage Funnel) bersifat probabilistik sebagai alat bantu evaluasi tulisan. Hasil skor komposit dan penanda kalimat bukan merupakan vonis hukum mutlak dan wajib ditinjau ulang oleh penulis atau penilai.",
  },
];
</script>

<template>
  <LegalDocument
    title="Ketentuan Layanan Lexik"
    intro="Aturan penggunaan layanan audit orisinalitas, perhitungan token, pembayaran, dan interpretasi skor deteksi."
    updated="November 2026"
    :sections="sections"
    :related="{ to: '/privasi', label: 'Baca Kebijakan Privasi' }"
  />
</template>
