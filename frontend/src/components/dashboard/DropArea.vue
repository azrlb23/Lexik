<script setup lang="ts">
import { ref } from "vue";

defineProps<{ file: File | null; isDragging: boolean; error: string }>();
const emit = defineEmits<{
  (e: "select", file: File): void;
  (e: "reset"): void;
  (e: "dragover", ev: DragEvent): void;
  (e: "dragleave", ev: DragEvent): void;
  (e: "drop", ev: DragEvent): void;
}>();

const input = ref<HTMLInputElement | null>(null);

function onChange(e: Event) {
  const target = e.target as HTMLInputElement;
  if (target.files && target.files.length > 0) emit("select", target.files[0]);
}

function pick() {
  input.value?.click();
}

function clear() {
  if (input.value) input.value.value = "";
  emit("reset");
}

defineExpose({ clear, pick });
</script>

<template>
  <div>
    <input ref="input" type="file" accept=".pdf,.docx,.txt" class="hidden" aria-label="Pilih berkas naskah" @change="onChange" />

    <Transition name="vt-drop-swap" mode="out-in">
      <div
        v-if="!file"
        key="empty"
        class="flex min-h-[172px] flex-col items-center justify-center rounded-xl border border-dashed px-6 py-8 text-center shadow-[0_2px_12px_-4px_rgba(16,24,32,0.04)] transition-colors duration-200"
        :class="isDragging ? 'border-[#354B60]/45 bg-[#F4F5F7]' : 'border-[#354B60]/20 bg-white/95 hover:border-[#354B60]/40 hover:bg-white'"
        @dragover.prevent="emit('dragover', $event)"
        @dragleave="emit('dragleave', $event)"
        @drop.prevent="emit('drop', $event)"
      >
        <svg class="h-9 w-9 text-[#354B60]" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true">
          <path stroke-linecap="round" stroke-linejoin="round" d="M12 16.5V9.75m0 0 3 3m-3-3-3 3M6.75 19.5a4.5 4.5 0 0 1-1.41-8.775 5.25 5.25 0 0 1 10.233-2.33 3 3 0 0 1 3.758 3.848A3.752 3.752 0 0 1 18 19.5H6.75Z" />
        </svg>
        <p class="mt-3.5 text-[16.5px] font-semibold tracking-[-0.02em] text-[#101820]">Tarik dan lepas naskah di sini</p>
        <p class="mt-1 text-[13px] text-[#354B60]">PDF, DOCX, TXT · Maksimal 15 MB</p>
        <button
          type="button"
          class="mt-4 inline-flex h-10 cursor-pointer items-center rounded-lg bg-[#101820] px-5 text-[13px] font-semibold text-[#F0F5F7] transition-colors duration-200 hover:bg-[#27323F] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] focus-visible:ring-offset-2"
          @click="pick"
        >
          Pilih berkas
        </button>
      </div>

      <div
        v-else
        key="selected"
        class="flex flex-col gap-4 border-y border-black/[0.05] py-5 transition-colors duration-200 sm:flex-row sm:items-center sm:justify-between"
        :class="isDragging ? 'border-[#354B60] bg-[#F4F5F7] px-3' : ''"
        @dragover.prevent="emit('dragover', $event)"
        @dragleave="emit('dragleave', $event)"
        @drop.prevent="emit('drop', $event)"
      >
        <div class="flex min-w-0 items-center gap-3.5">
          <div class="min-w-0">
            <p class="truncate text-[16.5px] font-semibold tracking-[-0.015em] text-[#101820]">{{ file.name }}</p>
            <p class="mt-0.5 text-[13px] tabular-nums text-[#354B60]">
              {{ (file.size / (1024 * 1024)).toFixed(2) }} MB · Siap diperiksa
            </p>
          </div>
        </div>

        <div class="flex shrink-0 items-center gap-1.5">
          <button
            type="button"
            aria-label="Ganti naskah"
            title="Ganti naskah"
            class="inline-flex h-9 w-9 cursor-pointer items-center justify-center rounded-full text-[#354B60] transition-colors hover:bg-[#F4F5F7] hover:text-[#101820] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]"
            @click="pick"
          >
            <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <path d="M21 12a9 9 0 0 0-9-9 9.75 9.75 0 0 0-6.74 2.74L3 8" />
              <path d="M3 3v5h5" />
              <path d="M3 12a9 9 0 0 0 9 9 9.75 9.75 0 0 0 6.74-2.74L21 16" />
              <path d="M16 16h5v5" />
            </svg>
          </button>
          <button
            type="button"
            aria-label="Hapus naskah"
            title="Hapus naskah"
            class="inline-flex h-9 w-9 cursor-pointer items-center justify-center rounded-full text-[#354B60] transition-colors hover:bg-[#FEE2E2] hover:text-[#B91C1C] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60]"
            @click="clear"
          >
            <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <path d="M3 6h18" />
              <path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6" />
              <path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2" />
              <line x1="10" x2="10" y1="11" y2="17" />
              <line x1="14" x2="14" y1="11" y2="17" />
            </svg>
          </button>
        </div>
      </div>
    </Transition>

    <Transition name="vt-mac-alert">
      <p v-if="error" role="alert" class="mt-3 text-[13.5px] font-medium text-[#B91C1C]">{{ error }}</p>
    </Transition>
  </div>
</template>
