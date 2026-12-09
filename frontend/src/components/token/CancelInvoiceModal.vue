<script setup lang="ts">
import { ref, toRef, watch } from "vue";
import { useModalA11y } from "../../composables/useModalA11y";

const REASONS = ["Salah pilih paket atau jumlah token", "Ingin mengubah metode pembayaran", "Menunda pembelian saat ini", "Lainnya"];

const props = defineProps<{ open: boolean; orderId: string | null; submitting?: boolean }>();
const emit = defineEmits<{ (e: "close"): void; (e: "confirm", reason: string): void }>();

const dialogRef = ref<HTMLElement | null>(null);
const selected = ref(REASONS[0]);
const customReason = ref("");

useModalA11y(toRef(props, "open"), dialogRef, () => { if (!props.submitting) emit("close"); });

watch(() => props.open, (isOpen) => {
  if (isOpen) {
    selected.value = REASONS[0];
    customReason.value = "";
  }
});

const isInvalid = () => Boolean(props.submitting) || (selected.value === "Lainnya" && customReason.value.trim().length < 3);

function submit() {
  if (isInvalid()) return;
  emit("confirm", selected.value === "Lainnya" ? customReason.value.trim() : selected.value);
}
</script>

<template>
  <Teleport to="body">
    <Transition name="vt-mac-modal">
      <div
        v-if="open"
        class="fixed inset-0 z-[70] flex items-end justify-center bg-[#101820]/35 p-4 backdrop-blur-[2px] sm:items-center"
        @click.self="!submitting && emit('close')"
      >
        <div ref="dialogRef" tabindex="-1" class="vt-mac-dialog w-full max-w-md rounded-lg border border-black/[0.06] bg-white p-5 shadow-float focus:outline-none" role="dialog" aria-modal="true" aria-labelledby="cancel-inv-title">
          <h2 id="cancel-inv-title" class="text-[18px] font-semibold tracking-[-0.02em] text-[#101820]">Batalkan transaksi?</h2>
          <p class="mt-1 text-[13px] text-[#354B60]">
            Pesanan <span class="font-mono font-medium text-[#101820]">{{ orderId }}</span> akan dibatalkan. Pilih alasan pembatalan:
          </p>
          <form class="mt-4 space-y-2" @submit.prevent="submit">
            <label
              v-for="r in REASONS"
              :key="r"
              class="flex cursor-pointer items-center gap-2.5 rounded-lg border px-3 py-2 text-[13.5px] transition-colors"
              :class="selected === r ? 'border-[#101820] bg-[#F7FAFC] font-medium text-[#101820]' : 'border-black/[0.07] text-[#354B60] hover:bg-[#FAFAFB]'"
            >
              <input v-model="selected" type="radio" name="cancel_reason" :value="r" class="h-4 w-4 accent-[#101820]" />
              <span>{{ r }}</span>
            </label>
            <input
              v-if="selected === 'Lainnya'"
              v-model="customReason"
              type="text"
              maxlength="200"
              placeholder="Tulis alasan pembatalan..."
              class="mt-1 h-10 w-full rounded-lg border border-black/[0.12] bg-white px-3 text-[13.5px] text-[#101820] placeholder:text-[#354B60]/60 focus:border-[#101820] focus:outline-none focus:ring-2 focus:ring-[#354B60]/20"
            />
            <div class="mt-5 flex flex-col-reverse gap-2 pt-2 sm:flex-row sm:justify-end">
              <button
                type="button"
                :disabled="submitting"
                class="inline-flex h-10 cursor-pointer items-center justify-center rounded-lg bg-[#F0F5F7] px-4 text-[13.5px] font-semibold text-[#101820] transition-colors hover:bg-[#E4EEF3] disabled:cursor-not-allowed disabled:opacity-50"
                @click="emit('close')"
              >Kembali</button>
              <button
                type="submit"
                :disabled="isInvalid()"
                class="inline-flex h-10 cursor-pointer items-center justify-center rounded-lg bg-[#B91C1C] px-4 text-[13.5px] font-semibold text-white transition-colors hover:bg-[#991B1B] disabled:cursor-not-allowed disabled:opacity-50"
              >{{ submitting ? "Membatalkan..." : "Batalkan transaksi" }}</button>
            </div>
          </form>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>
