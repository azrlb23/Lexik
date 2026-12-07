<script setup lang="ts">
import { computed, ref, watch } from "vue";

const props = withDefaults(defineProps<{ initialValue?: string; loading?: boolean }>(), { initialValue: "", loading: false });
const emit = defineEmits<{ (e: "verify", uuid: string): void }>();

const inputUuid = ref(props.initialValue);
const isFocused = ref(false);
const inputRef = ref<HTMLInputElement | null>(null);
const expanded = computed(() => isFocused.value || Boolean(inputUuid.value.trim()));

watch(() => props.initialValue, (val) => { inputUuid.value = val; });

function handleVerify() {
  if (inputUuid.value.trim() && !props.loading) emit("verify", inputUuid.value.trim());
}

function clearInput() {
  inputUuid.value = "";
  inputRef.value?.focus();
}
</script>

<template>
  <div class="mx-auto max-w-[760px]">
    <label
      class="mx-auto flex h-12 items-center rounded-full transition-all duration-300 ease-out"
      :class="expanded ? 'w-full max-w-[460px] gap-2.5 border border-black/[0.08] bg-white pl-4 pr-1.5 shadow-[0_4px_16px_-4px_rgba(16,24,32,0.08)] focus-within:ring-2 focus-within:ring-[#354B60]/20' : 'w-12 cursor-pointer justify-center border border-transparent bg-[#F4F5F7] hover:bg-[#EAECEF]'"
      @click="inputRef?.focus()"
    >
      <svg class="h-[18px] w-[18px] shrink-0 text-[#354B60]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="8" /><path d="m21 21-4.3-4.3" /></svg>
      <input
        ref="inputRef"
        v-model="inputUuid"
        type="text"
        aria-label="Kode UUID sertifikat"
        placeholder="Tempel kode UUID sertifikat"
        class="h-full border-0 bg-transparent text-[14.5px] font-medium tracking-tight text-[#101820] placeholder:text-[#7394AC] focus:outline-none"
        :class="expanded ? 'min-w-0 flex-1 opacity-100' : 'w-0 opacity-0'"
        @focus="isFocused = true"
        @blur="isFocused = false"
        @keyup.enter="handleVerify"
      />
      <button v-if="expanded && inputUuid" type="button" aria-label="Bersihkan input" class="cursor-pointer p-1 text-[18px] leading-none text-[#354B60] transition-colors hover:text-[#101820]" @mousedown.prevent @click.stop="clearInput">&times;</button>
      <button
        v-if="expanded"
        type="button"
        :disabled="!inputUuid.trim() || loading"
        aria-label="Verifikasi sertifikat"
        title="Verifikasi sertifikat"
        class="inline-flex h-9 w-9 shrink-0 cursor-pointer items-center justify-center rounded-full bg-[#101820] text-white transition-colors hover:bg-[#354B60] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] disabled:cursor-not-allowed disabled:bg-[#EAECEF] disabled:text-[#354B60]/60"
        @mousedown.prevent
        @click.stop="handleVerify"
      >
        <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14m-6-6 6 6-6 6" /></svg>
      </button>
    </label>
    <p class="mt-4 text-center text-[13px] leading-[1.6] text-[#354B60]">Kode UUID ada di bawah sertifikat.</p>
  </div>
</template>
