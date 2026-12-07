<script setup lang="ts">
import { computed, ref } from "vue";
import { useRouter } from "vue-router";
import RiwayatFilters, { type RiwayatFilter } from "../components/riwayat/RiwayatFilters.vue";
import RiwayatRow from "../components/riwayat/RiwayatRow.vue";
import { isActiveStatus, isFailedStatus, useAuditTasks } from "../composables/useAuditTasks";

const router = useRouter();
const { tasks, loading, error, page, pages, total, refresh, changePage, cancel, removeDocument, exportCsv } = useAuditTasks();
const filter = ref<RiwayatFilter>("ALL");
const query = ref("");
const pendingCancel = ref<string | null>(null);
const pendingDelete = ref<string | null>(null);
const pageBtn = "inline-flex h-9 w-9 cursor-pointer items-center justify-center rounded-full border-0 bg-[#F0F5F7] text-[#101820] transition-colors duration-200 hover:bg-[#E4EEF3] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] disabled:cursor-not-allowed disabled:opacity-40";
const modalCancelBtn = "inline-flex h-11 cursor-pointer items-center justify-center rounded-full border-0 bg-[#F0F5F7] px-6 text-[14.5px] font-semibold text-[#101820] transition-colors duration-200 hover:bg-[#E4EEF3] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]";

const shown = computed(() => {
  const q = query.value.trim().toLowerCase();
  return tasks.value.filter((t) => {
    if (q && !t.title.toLowerCase().includes(q)) return false;
    if (filter.value === "SUCCESS") return t.status === "SUCCESS";
    if (filter.value === "ACTIVE") return isActiveStatus(t.status);
    if (filter.value === "FAILED") return isFailedStatus(t.status);
    return true;
  });
});

async function confirmCancel() {
  const id = pendingCancel.value;
  pendingCancel.value = null;
  if (id) await cancel(id);
}

async function confirmDelete() {
  const docId = pendingDelete.value;
  pendingDelete.value = null;
  if (docId) await removeDocument(docId);
}
</script>

<template>
  <div class="mx-auto max-w-[1360px] px-4 pb-24 pt-5 font-['Helvetica_Neue',Helvetica,Inter,system-ui,sans-serif] text-[#101820] sm:px-6 sm:pt-7">
    <div class="mb-4 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
      <div>
        <h1 class="text-[20px] font-semibold tracking-[-0.02em] text-[#101820]">Riwayat Pemeriksaan</h1>
        <p class="mt-1 text-[14px] text-[#354B60]">{{ total }} pemeriksaan tercatat</p>
      </div>
      <div class="flex items-center justify-end gap-2">
        <label
          class="relative flex h-10 w-full cursor-text items-center overflow-hidden rounded-full bg-white shadow-[0_1px_4px_rgba(16,24,32,0.10)] transition-[max-width,box-shadow] duration-200 ease-out focus-within:max-w-[260px] focus-within:px-3.5 focus-within:gap-2 focus-within:shadow-[0_2px_8px_rgba(16,24,32,0.14)]"
          :class="query.trim() ? 'max-w-[260px] px-3.5 gap-2' : 'max-w-[40px] pl-[12px] pr-2'"
        >
          <span class="sr-only">Cari judul naskah</span>
          <svg class="h-4 w-4 shrink-0 text-[#101820]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="8" /><path d="m21 21-4.3-4.3" /></svg>
          <input
            v-model="query"
            type="search"
            placeholder="Cari judul naskah..."
            autocomplete="off"
            :class="query.trim() ? 'w-full opacity-100' : 'w-0 opacity-0 focus:w-full focus:opacity-100'"
            class="h-full min-w-0 border-0 bg-transparent text-[13.5px] text-[#101820] placeholder:text-[#354B60]/70 outline-none transition-opacity duration-200"
          />
        </label>
        <RiwayatFilters v-model:filter="filter" />
        <button type="button" :disabled="tasks.length === 0" aria-label="Unduh CSV" title="Unduh CSV" class="inline-flex h-10 w-10 shrink-0 cursor-pointer items-center justify-center rounded-full bg-white text-[#101820] shadow-[0_1px_4px_rgba(16,24,32,0.10)] transition-colors duration-200 hover:bg-[#FAFAFB] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] disabled:cursor-not-allowed disabled:opacity-40" @click="exportCsv">
          <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" /><polyline points="7 10 12 15 17 10" /><line x1="12" x2="12" y1="15" y2="3" /></svg>
        </button>
        <router-link to="/periksa" aria-label="Periksa naskah baru" title="Periksa naskah baru" class="inline-flex h-10 w-10 shrink-0 cursor-pointer items-center justify-center rounded-full bg-[#101820] text-white transition-colors duration-200 hover:bg-[#27323F] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] focus-visible:ring-offset-2">
          <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14M5 12h14" /></svg>
        </router-link>
      </div>
    </div>

    <section class="overflow-hidden rounded-xl border border-black/[0.05] bg-white shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)]" aria-label="Daftar pemeriksaan">
      <p v-if="pages > 1 && (query.trim() || filter !== 'ALL')" class="border-b border-black/[0.05] bg-[#F7FAFC]/40 px-5 py-2 text-[13px] text-[#354B60]">Menyaring halaman ini ({{ shown.length }} dari {{ total }} total pemeriksaan)</p>

      <ul v-if="loading" class="divide-y divide-black/[0.05] animate-pulse" role="status" aria-label="Memuat riwayat">
        <li v-for="n in 4" :key="n" class="flex flex-col gap-3 px-5 py-4 sm:flex-row sm:items-center sm:justify-between sm:gap-6">
          <div class="min-w-0 flex-1 space-y-2"><div class="h-4 w-56 max-w-full rounded bg-[#EAECEF]" /><div class="h-3 w-40 rounded bg-[#F4F5F7]" /></div>
          <div class="flex items-center justify-between gap-4 sm:justify-end">
            <div class="space-y-1.5 sm:text-right"><div class="h-5 w-14 rounded bg-[#EAECEF] sm:ml-auto" /><div class="h-3 w-16 rounded bg-[#F4F5F7]" /></div>
            <div class="flex items-center gap-2"><div class="h-9 w-9 rounded-full bg-[#F4F5F7]" /><div class="h-9 w-9 rounded-full bg-[#F4F5F7]" /></div>
          </div>
        </li>
      </ul>
      <div v-else-if="error" class="px-5 py-16 text-center">
        <p class="text-[16px] font-semibold text-[#B91C1C]">{{ error }}</p>
        <button type="button" class="mt-4 inline-flex h-10 cursor-pointer items-center rounded-lg border-0 bg-[#F0F5F7] px-5 text-[13.5px] font-semibold text-[#101820] transition-colors duration-200 hover:bg-[#E4EEF3] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]" @click="refresh">Coba lagi</button>
      </div>
      <div v-else-if="shown.length === 0" class="px-5 py-16 text-center">
        <p class="text-[17px] font-semibold text-[#101820]">{{ tasks.length === 0 ? "Belum ada pemeriksaan" : "Tidak ada yang cocok" }}</p>
        <p class="mx-auto mt-1.5 max-w-sm text-[14.5px] text-[#354B60]">{{ tasks.length === 0 ? "Unggah naskah pertama Anda dan hasilnya akan muncul di sini." : "Ubah kata kunci atau pilihan status." }}</p>
        <router-link v-if="tasks.length === 0" to="/periksa" class="mt-5 inline-flex h-9 cursor-pointer items-center rounded-lg bg-[#101820] px-4 text-[13.5px] font-semibold text-[#F0F5F7] transition-colors duration-200 hover:bg-[#27323F] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] focus-visible:ring-offset-2">Periksa naskah</router-link>
      </div>
      <ul v-else class="divide-y divide-black/[0.05]">
        <RiwayatRow v-for="t in shown" :key="t.id" :task="t" @open="(id) => router.push(`/audits/${id}`)" @cancel="(id) => (pendingCancel = id)" @delete="(docId) => (pendingDelete = docId)" />
      </ul>

      <div v-if="pages > 1" class="flex items-center justify-between gap-3 border-t border-black/[0.05] bg-[#F7FAFC]/60 px-5 py-3.5">
        <button type="button" :class="pageBtn" :disabled="page <= 1" aria-label="Halaman sebelumnya" title="Halaman sebelumnya" @click="changePage(page - 1)">
          <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m15 18-6-6 6-6" /></svg>
        </button>
        <span class="text-[13.5px] tabular-nums text-[#354B60]">Halaman {{ page }} dari {{ pages }} ({{ total }} total)</span>
        <button type="button" :class="pageBtn" :disabled="page >= pages" aria-label="Halaman berikutnya" title="Halaman berikutnya" @click="changePage(page + 1)">
          <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m9 18 6-6-6-6" /></svg>
        </button>
      </div>
    </section>

    <div v-if="pendingCancel" class="fixed inset-0 z-[60] flex items-end justify-center bg-[#101820]/35 p-4 backdrop-blur-[2px] sm:items-center" @click.self="pendingCancel = null">
      <div class="w-full max-w-md rounded-2xl border border-black/[0.05] bg-white p-7 shadow-float" role="dialog" aria-modal="true" aria-labelledby="batal-judul">
        <h2 id="batal-judul" class="text-[22px] font-semibold tracking-[-0.03em] text-[#101820]">Batalkan pemeriksaan?</h2>
        <p class="mt-2 text-[15px] leading-relaxed text-[#354B60]">Pemeriksaan dihentikan dan token Anda dikembalikan.</p>
        <div class="mt-7 flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <button type="button" :class="modalCancelBtn" @click="pendingCancel = null">Kembali</button>
          <button type="button" class="inline-flex h-9 cursor-pointer items-center justify-center rounded-lg bg-[#101820] px-4 text-[13.5px] font-semibold text-[#F0F5F7] transition-colors duration-200 hover:bg-[#27323F] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]" @click="confirmCancel">Ya, batalkan</button>
        </div>
      </div>
    </div>

    <div v-if="pendingDelete" class="fixed inset-0 z-[60] flex items-end justify-center bg-[#101820]/35 p-4 backdrop-blur-[2px] sm:items-center" @click.self="pendingDelete = null">
      <div class="w-full max-w-md rounded-2xl border border-black/[0.05] bg-white p-7 shadow-float" role="dialog" aria-modal="true" aria-labelledby="hapus-judul">
        <h2 id="hapus-judul" class="text-[22px] font-semibold tracking-[-0.03em] text-[#101820]">Hapus naskah permanen?</h2>
        <p class="mt-2 text-[15px] leading-relaxed text-[#354B60]">Berkas naskah, laporan audit, dan riwayat parafrase terkait dihapus permanen. Sertifikat dan kode QR naskah ini juga tidak akan valid lagi. Tindakan ini tidak dapat dibatalkan.</p>
        <div class="mt-7 flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <button type="button" :class="modalCancelBtn" @click="pendingDelete = null">Kembali</button>
          <button type="button" class="inline-flex h-9 cursor-pointer items-center justify-center rounded-lg bg-[#B91C1C] px-4 text-[13.5px] font-semibold text-white transition-colors duration-200 hover:bg-[#991B1B] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]" @click="confirmDelete">Ya, hapus permanen</button>
        </div>
      </div>
    </div>
  </div>
</template>
