<script setup lang="ts">
import { ref, watch } from "vue";
import { VtIcon } from "../common";

const props = withDefaults(defineProps<{ initialValue?: string; loading?: boolean }>(), { initialValue: "", loading: false });
const emit = defineEmits<{ (e: "verify", uuid: string): void }>();

const inputUuid = ref(props.initialValue);
watch(() => props.initialValue, (val) => { inputUuid.value = val; });

function handleVerify() {
  if (inputUuid.value.trim() && !props.loading) emit("verify", inputUuid.value.trim());
}
</script>

<template>
  <div class="mx-auto max-w-[760px]">
    <div class="flex flex-col items-stretch gap-2 rounded-xl border border-black/[0.06] bg-white p-2 pl-6 shadow-[0_2px_12px_-4px_rgba(16,24,32,0.06)] transition-all duration-300 focus-within:ring-2 focus-within:ring-[#354B60]/25 sm:flex-row sm:items-center sm:rounded-full">
      <div class="flex min-w-0 flex-grow items-center">
        <VtIcon name="search" tone="current" class="mr-3 h-[18px] w-[18px] shrink-0 text-[#354B60]" />
        <input
          v-model="inputUuid"
          type="text"
          aria-label="Kode UUID sertifikat"
          placeholder="Tempel kode UUID sertifikat"
          class="w-full min-w-0 border-0 bg-transparent py-3 pr-3 text-[15px] font-medium tracking-tight text-[#101820] placeholder:text-[#7394AC] focus:outline-none"
          @keyup.enter="handleVerify"
        />
        <button
          v-if="inputUuid"
          type="button"
          aria-label="Bersihkan input"
          @click="inputUuid = ''"
          class="mr-2 cursor-pointer p-1 text-[18px] leading-none text-[#354B60] transition-colors hover:text-[#101820]"
        >
          &times;
        </button>
      </div>

      <button
        type="button"
        :disabled="!inputUuid.trim() || loading"
        @click="handleVerify"
        class="inline-flex h-[52px] cursor-pointer items-center justify-center whitespace-nowrap rounded-full bg-[#101820] px-8 text-[14px] font-semibold text-[#F0F5F7] transition-colors duration-200 hover:bg-[#354B60] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:bg-[#EAECEF] disabled:text-[#354B60]/60"
      >
        {{ loading ? "Memvalidasi..." : "Verifikasi sertifikat" }}
      </button>
    </div>

    <div class="mt-4 flex flex-wrap items-center justify-center gap-2 text-center text-[13px] leading-[1.6] text-[#354B60]">
      <span>Kode UUID ada di bawah sertifikat.</span>
    </div>
  </div>
</template>
