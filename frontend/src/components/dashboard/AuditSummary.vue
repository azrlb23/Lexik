<script setup lang="ts">
import type { DocumentEstimate } from "../../services/documentService";

const props = defineProps<{
  balance: number;
  fileName: string;
  estimate: DocumentEstimate | null;
  isEstimating: boolean;
  estimateError: string;
  needsConsent: boolean;
  consent: boolean;
  isReady: boolean;
  isUploading: boolean;
}>();
const emit = defineEmits<{ (e: "update:consent", value: boolean): void; (e: "start"): void; (e: "topup"): void }>();

const cost = () => (props.estimate ? props.estimate.token_cost : null);
const remaining = () => (cost() === null ? null : Math.max(0, props.balance - (cost() as number)));
const insufficient = () => cost() !== null && props.balance < (cost() as number);
const overPlan = () => props.estimate !== null && !props.estimate.within_plan;
const words = () => (props.estimate ? props.estimate.word_count.toLocaleString("id-ID") : "-");
</script>

<template>
  <div class="lg:sticky lg:top-28">
    <div class="text-[13px] font-medium text-[#354B60]">Ringkasan</div>
    <p class="mt-1 truncate text-[17px] font-semibold tracking-[-0.015em] text-[#101820]">{{ fileName || "Belum ada naskah dipilih" }}</p>

    <div v-if="!fileName" class="mt-5 border-t border-black/[0.05] pt-5 text-[14px] leading-[1.6] text-[#354B60]">
      <p>Pilih atau tarik naskah di sebelah kiri untuk melihat estimasi kata dan biaya token.</p>
      <p class="mt-3 text-[13px] font-medium text-[#354B60]">Saldo Anda saat ini: {{ balance }} token.</p>
    </div>

    <template v-else>
      <dl class="mt-6 space-y-3 text-[14.5px]">
        <div class="flex items-center justify-between">
          <dt class="text-[#354B60]">Jumlah kata</dt>
          <dd class="font-semibold tabular-nums text-[#101820]">{{ isEstimating ? "Menghitung..." : words() }}</dd>
        </div>
        <div class="flex items-center justify-between">
          <dt class="text-[#354B60]">Saldo token</dt>
          <dd class="font-semibold tabular-nums text-[#101820]">{{ balance }}</dd>
        </div>
        <div class="flex items-center justify-between">
          <dt class="text-[#354B60]">Biaya pemeriksaan</dt>
          <dd class="font-semibold tabular-nums text-[#101820]">{{ cost() === null ? "-" : "-" + cost() }}</dd>
        </div>
      </dl>

      <div class="mt-5 border-t border-black/[0.05] pt-5">
        <div class="text-[12.5px] text-[#354B60]">Saldo setelah pemeriksaan</div>
        <div class="mt-1 text-[36px] font-semibold leading-none tracking-[-0.04em] tabular-nums" :class="insufficient() ? 'text-[#B91C1C]' : 'text-[#101820]'">
          {{ remaining() === null ? "-" : remaining() }} <span class="text-[15px] font-medium tracking-normal text-[#354B60]">token</span>
        </div>
        <p class="mt-2 text-[12.5px] leading-[1.5] text-[#354B60]">1 token untuk tiap 2.500 kata, maksimal 5 token per naskah.</p>
      </div>

      <Transition name="vt-mac-alert" mode="out-in">
        <p v-if="estimateError" key="estimate-error" role="alert" class="mt-4 text-[14px] leading-[1.6] text-[#B91C1C]">{{ estimateError }}</p>
        <p v-else-if="overPlan()" key="over-plan" role="alert" class="mt-4 text-[14px] leading-[1.6] text-[#B91C1C]">
          Akun FREE dibatasi {{ estimate?.max_free_words.toLocaleString("id-ID") }} kata per naskah.
          <button type="button" class="cursor-pointer font-semibold underline" @click="emit('topup')">Lihat paket Premium</button>
        </p>
        <p v-else-if="insufficient()" key="insufficient" role="alert" class="mt-4 text-[14px] leading-[1.6] text-[#B91C1C]">
          Saldo tidak cukup.
          <button type="button" class="cursor-pointer font-semibold underline" @click="emit('topup')">Isi token</button>
        </p>
      </Transition>

      <label v-if="needsConsent" class="mt-4 flex min-h-[44px] cursor-pointer select-none items-center gap-2.5 text-[13.5px] leading-tight text-[#354B60]">
        <input type="checkbox" class="h-[18px] w-[18px] shrink-0 rounded accent-[#354B60]" :checked="consent" @change="emit('update:consent', ($event.target as HTMLInputElement).checked)" />
        <span>Setujui pemrosesan teks naskah untuk evaluasi AI.</span>
      </label>

      <button
        type="button"
        :disabled="!isReady"
        class="mt-5 flex h-11 w-full cursor-pointer items-center justify-center rounded-lg bg-[#101820] text-[14.5px] font-semibold text-[#F0F5F7] transition-colors duration-200 hover:bg-[#354B60] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:bg-[#F4F5F7] disabled:text-[#354B60]"
        @click="emit('start')"
      >
        {{ isUploading ? "Mengunggah ke antrean..." : "Mulai periksa" }}
      </button>
    </template>
  </div>
</template>
