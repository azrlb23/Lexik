<script setup lang="ts">
import { ref, toRef } from "vue";
import { useModalA11y } from "../../composables/useModalA11y";

const props = withDefaults(
  defineProps<{
    open: boolean;
    title: string;
    message: string;
    confirmLabel: string;
    cancelLabel?: string;
    tone?: "dark" | "danger";
  }>(),
  { cancelLabel: "Kembali", tone: "dark" },
);
const emit = defineEmits<{ (e: "close"): void; (e: "confirm"): void }>();

const dialogRef = ref<HTMLElement | null>(null);
useModalA11y(toRef(props, "open"), dialogRef, () => emit("close"));

const buttonBase =
  "inline-flex h-10 cursor-pointer items-center justify-center rounded-lg px-4 text-[13.5px] font-semibold transition-colors duration-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#354B60] focus-visible:ring-offset-2";
</script>

<template>
  <Teleport to="body">
    <Transition name="vt-mac-modal">
      <div
        v-if="open"
        class="fixed inset-0 z-[70] flex items-end justify-center bg-[#101820]/35 p-4 backdrop-blur-[2px] sm:items-center"
        @click.self="emit('close')"
      >
        <div
          ref="dialogRef"
          tabindex="-1"
          class="vt-mac-dialog w-full max-w-sm rounded-lg border border-black/[0.06] bg-white p-5 shadow-float focus:outline-none"
          role="alertdialog"
          aria-modal="true"
          aria-labelledby="confirm-dialog-title"
          aria-describedby="confirm-dialog-desc"
        >
          <h2 id="confirm-dialog-title" class="text-[18px] font-semibold tracking-[-0.02em] text-[#101820]">{{ title }}</h2>
          <p id="confirm-dialog-desc" class="mt-1.5 text-[14px] leading-relaxed text-[#354B60]">{{ message }}</p>
          <div class="mt-5 flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
            <button type="button" :class="[buttonBase, 'bg-[#F0F5F7] text-[#101820] hover:bg-[#E4EEF3]']" @click="emit('close')">{{ cancelLabel }}</button>
            <button
              type="button"
              :class="[buttonBase, tone === 'danger' ? 'bg-[#B91C1C] text-white hover:bg-[#991B1B]' : 'bg-[#101820] text-[#F0F5F7] hover:bg-[#27323F]']"
              @click="emit('confirm')"
            >{{ confirmLabel }}</button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>
