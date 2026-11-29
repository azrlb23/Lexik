<script setup lang="ts">
const sections = [
  {
    title: "1. Perlindungan data pribadi",
    body: "VeriText AI hanya memproses data akun dan naskah yang Anda berikan, semata-mata untuk memeriksa dan memperbaiki tulisan Anda. Data tidak dipakai untuk tujuan lain.",
  },
  {
    title: "2. Naskah tidak masuk database pembanding",
    body: "Naskah yang Anda unggah bersifat rahasia dan tidak pernah dimasukkan ke database pembanding. Naskah Anda tidak akan dipakai untuk memeriksa tulisan pengguna lain.",
  },
  {
    title: "3. Penghapusan permanen",
    body: "Saat Anda menghapus naskah dari halaman Riwayat atau menghapus akun, berkas, laporan, dan percakapan asisten yang terkait dihapus permanen dari server dan tidak dapat dipulihkan. Sertifikat dan kode QR naskah tersebut ikut tidak berlaku.",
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
    body: "Untuk menjalankan pemeriksaan plagiarisme web, evaluasi gaya bahasa, dan asisten parafrase sesuai persetujuan Anda saat mengunggah atau memakai fitur AI (UU PDP No. 27/2022), potongan kalimat atau kueri penelusuran dapat dikirim secara terenkripsi ke pemroses pihak ketiga berikut: Google Gemini, DeepSeek, OpenRouter (jalur berbayar tanpa pelatihan publik), dan DuckDuckGo Search, serta Midtrans untuk pemrosesan pembayaran token.",
  },
];

</script>

<template>
  <div class="mx-auto max-w-[920px] px-4 pb-20 pt-8 font-sans sm:px-6 sm:pt-12">
    <div class="mb-6">
      <router-link
        to="/"
        class="vt-btn-light inline-flex min-h-[44px] items-center gap-2 rounded-full px-5 text-[14px] font-semibold text-[#14111C] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#0F766E]"
      >
        <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 18l-6-6 6-6" /></svg>
        Kembali ke Beranda
      </router-link>
    </div>

    <article class="rounded-[32px] border border-[#E8ECEB] bg-white p-6 shadow-float sm:p-10">
      <header class="border-b border-[#E8ECEB] pb-6">
        <h1 class="text-[28px] font-semibold leading-[1.15] tracking-[-0.035em] text-[#14111C] sm:text-[34px]">
          Kebijakan Privasi VeriText AI
        </h1>
        <p class="mt-3 text-[15px] leading-[1.6] text-[#4B4757]">
          Komitmen kami menjaga kerahasiaan naskah, identitas pengguna, dan kepastian penghapusan data Anda.
        </p>
        <p class="mt-2 text-[13px] font-medium text-[#5E5A6B]">Pembaruan terakhir: November 2026</p>
      </header>

      <div class="mt-6 space-y-6">
        <section v-for="sec in sections" :key="sec.title" class="border-t border-[#E8ECEB] pt-5 first:border-t-0 first:pt-0">
          <h2 class="text-[17px] font-semibold tracking-[-0.02em] text-[#14111C]">{{ sec.title }}</h2>
          <p class="mt-2 text-[14.5px] leading-[1.7] text-[#4B4757]">{{ sec.body }}</p>
        </section>
      </div>
    </article>
  </div>
</template>
