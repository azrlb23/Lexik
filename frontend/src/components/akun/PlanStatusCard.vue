<script setup lang="ts">
import { computed } from "vue";
import { useAuthStore } from "../../stores/auth";

const authStore = useAuthStore();
const isPremium = computed(() => authStore.role === "PREMIUM");
const trialLeft = computed(() => authStore.user?.ai_trial_remaining ?? 0);
const chatLeft = computed(() => authStore.user?.ai_chat_allowance_remaining ?? 0);

const features = [
  { name: "Batas ukuran & kata naskah", free: "Maks. 2.500 kata", premium: "Hingga 15 MB (penuh)", freeOk: true },
  { name: "Deteksi 3-lapis (Leksikal, Semantik, AI)", free: "Tersedia", premium: "Tersedia", freeOk: true },
  { name: "Laporan audit interaktif di web", free: "Lihat saja (view-only)", premium: "Penuh + tulis ulang", freeOk: true },
  { name: "Unduh sertifikat PDF resmi ber-QR", free: "Tidak tersedia", premium: "Tersedia tanpa batas", freeOk: false },
  { name: "Ekspor naskah revisi (.DOCX & .PDF)", free: "Tidak tersedia", premium: "Tersedia", freeOk: false },
  { name: "Parafrase AI (Kalimat & Paragraf)", free: "Kuota trial 3 sesi", premium: "Penuh (10 interaksi / token)", freeOk: true },
  { name: "Masa berlaku status & token", free: "Token tidak kedaluwarsa", premium: "Premium permanen", freeOk: true },
];
</script>

<template>
  <section aria-labelledby="plan-judul">
    <div class="flex flex-col gap-5 border-b border-black/[0.05] pb-6 sm:flex-row sm:items-center sm:justify-between">
      <div>
        <div class="flex items-center gap-2.5">
          <h2 id="plan-judul" class="text-[20px] font-semibold tracking-[-0.025em] text-[#101820]">Paket &amp; Hak Fitur</h2>
          <span class="text-[12.5px] font-semibold" :class="isPremium ? 'text-[#354B60]' : 'text-[#7394AC]'">
            {{ isPremium ? "Premium Aktif Permanen" : "Paket Gratis" }}
          </span>
        </div>
        <p class="mt-1 text-[14px] text-[#354B60]">
          {{ isPremium
            ? "Seluruh fitur naskah panjang, ekspor PDF ber-QR, dan Parafrase AI penuh telah terbuka permanen."
            : "Pembelian token pertama otomatis mengaktifkan seluruh fitur Premium tanpa biaya langganan bulanan." }}
        </p>
      </div>
      <router-link
        to="/billing"
        class="inline-flex h-9 shrink-0 cursor-pointer items-center justify-center rounded-full px-4 text-[13.5px] font-semibold"
        :class="isPremium ? 'vt-btn-light' : 'vt-btn-dark'"
      >{{ isPremium ? "Kelola & Isi Token" : "Upgrade ke Premium" }}</router-link>
    </div>

    <div class="grid gap-4 border-b border-black/[0.05] py-5 sm:grid-cols-3">
      <div>
        <p class="text-[12.5px] text-[#354B60]">Saldo token aktif</p>
        <p class="mt-1 text-[22px] font-semibold tabular-nums text-[#101820]">{{ authStore.tokenBalance }} <span class="text-[14px] font-medium text-[#354B60]">token</span></p>
      </div>
      <div>
        <p class="text-[12.5px] text-[#354B60]">Kuota trial AI</p>
        <p class="mt-1 text-[22px] font-semibold tabular-nums text-[#101820]">{{ trialLeft }} <span class="text-[14px] font-medium text-[#7394AC]">/ 3 sesi</span></p>
      </div>
      <div>
        <p class="text-[12.5px] text-[#354B60]">Kuota interaksi Parafrase AI</p>
        <p class="mt-1 text-[22px] font-semibold tabular-nums text-[#101820]">{{ chatLeft }} <span class="text-[14px] font-medium text-[#7394AC]">pesan tersisa</span></p>
      </div>
    </div>

    <div class="mt-5 overflow-x-auto">
      <table class="w-full min-w-[540px] text-left text-[13.5px]">
        <thead>
          <tr class="border-b border-black/[0.05] text-[12.5px] font-semibold text-[#354B60]">
            <th class="pb-3 pr-4">Fasilitas</th>
            <th class="pb-3 pr-4" :class="!isPremium ? 'text-[#101820]' : ''">Gratis {{ !isPremium ? "(Aktif)" : "" }}</th>
            <th class="pb-3" :class="isPremium ? 'text-[#354B60]' : ''">Premium {{ isPremium ? "(Aktif)" : "" }}</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-black/[0.05]">
          <tr v-for="f in features" :key="f.name">
            <td class="py-3 pr-4 font-medium text-[#101820]">{{ f.name }}</td>
            <td class="py-3 pr-4" :class="f.freeOk ? 'text-[#354B60]' : 'text-[#7394AC]'">{{ f.free }}</td>
            <td class="py-3 font-medium" :class="isPremium ? 'text-[#354B60]' : 'text-[#101820]'">{{ f.premium }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>
