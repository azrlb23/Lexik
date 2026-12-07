<script setup lang="ts">
import { rupiah, type PurchaseTarget } from "../../composables/useTokenPurchase";

defineProps<{ target: PurchaseTarget | null; processing: boolean }>();
defineEmits<{ (e: "close"): void; (e: "confirm"): void }>();
</script>

<template>
  <div v-if="target" class="fixed inset-0 z-[60] flex items-end justify-center bg-[#101820]/20 p-4 backdrop-blur-[2px] sm:items-center" @click.self="$emit('close')" @keydown.esc="$emit('close')">
    <div class="w-full max-w-md rounded-2xl border border-black/[0.05] bg-white p-7 shadow-float" role="dialog" aria-modal="true" aria-labelledby="beli-judul">
      <h2 id="beli-judul" class="text-[22px] font-semibold tracking-[-0.03em] text-[#101820]">Konfirmasi pembelian</h2>
      <dl class="mt-5 space-y-3 border-y border-black/[0.05] py-4 text-[15px]">
        <div class="flex justify-between gap-4"><dt class="text-[#354B60]">Pilihan</dt><dd class="text-right font-semibold text-[#101820]">{{ target.name }}</dd></div>
        <div class="flex justify-between gap-4"><dt class="text-[#354B60]">Token</dt><dd class="font-semibold tabular-nums text-[#101820]">{{ target.tokens }}</dd></div>
        <div class="flex justify-between gap-4"><dt class="text-[#354B60]">Total</dt><dd class="text-[18px] font-semibold tabular-nums text-[#101820]">{{ rupiah(target.price) }}</dd></div>
      </dl>
      <p class="mt-4 text-[14px] leading-relaxed text-[#354B60]">Anda memilih metode bayar di langkah berikutnya. Token masuk otomatis setelah pembayaran berhasil.</p>
      <div class="mt-7 flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
        <button type="button" class="vt-btn-light inline-flex h-12 cursor-pointer items-center justify-center rounded-full px-6 text-[15px] font-semibold focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]" @click="$emit('close')">Batal</button>
        <button type="button" :disabled="processing" class="vt-btn-dark inline-flex h-12 cursor-pointer items-center justify-center rounded-full px-6 text-[15px] font-semibold focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] focus-visible:ring-offset-2 disabled:opacity-40" @click="$emit('confirm')">{{ processing ? "Memproses..." : "Lanjut ke pembayaran" }}</button>
      </div>
    </div>
  </div>
</template>
