<script setup lang="ts">
import { computed, nextTick, ref } from "vue";
import { reportBlocksService } from "../../services/reportBlocksService";
import type { OoxmlBlock, OoxmlTableCell } from "../../types/ooxml";
import { apiErrorMessage } from "../../utils/errorMessage";

const props = withDefaults(defineProps<{ reportId: string; block: OoxmlBlock; editable?: boolean }>(), {
  editable: true,
});
const emit = defineEmits<{ (e: "updated", newBlock: OoxmlBlock): void; (e: "error", msg: string): void }>();

const editing = ref<{ row: number; col: number } | null>(null);
const draft = ref("");
const busy = ref(false);
const inputRef = ref<HTMLTextAreaElement[] | HTMLTextAreaElement | null>(null);

const canEdit = computed(() => props.editable !== false);
const rows = computed(() => props.block.rows || []);
const colCount = computed(() => Math.max(1, props.block.colWidthsPct?.length || rows.value[0]?.length || 1));

const toHtml = (val: string) =>
  val.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/\r?\n/g, "<br/>");
const cellPos = (c: OoxmlTableCell, ri: number, ci: number) => ({ row: c.row ?? ri, col: c.col ?? ci });
const isEditingCell = (c: OoxmlTableCell, ri: number, ci: number) => {
  const pos = cellPos(c, ri, ci);
  return editing.value?.row === pos.row && editing.value?.col === pos.col;
};

async function startEdit(cell: OoxmlTableCell, ri: number, ci: number) {
  if (!canEdit.value || busy.value || isEditingCell(cell, ri, ci)) return;
  editing.value = cellPos(cell, ri, ci);
  draft.value = cell.text || "";
  await nextTick();
  const el = Array.isArray(inputRef.value) ? inputRef.value[0] : inputRef.value;
  el?.focus();
}

function cancelEdit() {
  editing.value = null;
  draft.value = "";
}

async function saveCell() {
  if (!editing.value || busy.value) return;
  busy.value = true;
  try {
    const updated = await reportBlocksService.mutateTable(props.reportId, props.block.block_id, {
      action: "update_cell", row_idx: editing.value.row, col_idx: editing.value.col, html: toHtml(draft.value),
    });
    editing.value = null;
    emit("updated", updated);
  } catch (err: any) {
    emit("error", apiErrorMessage(err, "Gagal memperbarui isi sel tabel."));
  } finally {
    busy.value = false;
  }
}

async function runAction(action: "add_row" | "delete_row" | "add_col" | "delete_col") {
  if (!canEdit.value || busy.value) return;
  const isRow = action.endsWith("row");
  const idx = editing.value
    ? (isRow ? editing.value.row : editing.value.col)
    : Math.max(0, (isRow ? rows.value.length : colCount.value) - 1);
  busy.value = true;
  try {
    const updated = await reportBlocksService.mutateTable(props.reportId, props.block.block_id, { action, index: idx });
    editing.value = null;
    emit("updated", updated);
  } catch (err: any) {
    emit("error", apiErrorMessage(err, "Gagal mengubah struktur tabel."));
  } finally {
    busy.value = false;
  }
}
</script>

<template>
  <div class="group my-3">
    <div v-if="canEdit" class="mb-1.5 flex flex-wrap items-center justify-between gap-2">
      <span class="text-[11px] text-[#64748B]">Klik sel untuk sunting</span>
      <div class="flex flex-wrap items-center gap-1.5">
        <button type="button" :disabled="busy" class="cursor-pointer rounded-full border border-[#DCE3E1] bg-white px-2.5 py-0.5 text-[11px] font-medium text-[#14111C] hover:border-[#0F766E] hover:text-[#0F766E] disabled:cursor-not-allowed disabled:opacity-40" @click="runAction('add_row')">+ Baris</button>
        <button type="button" :disabled="busy || rows.length <= 1" class="cursor-pointer rounded-full border border-[#DCE3E1] bg-white px-2.5 py-0.5 text-[11px] font-medium text-[#4B4757] hover:border-[#EF4444] hover:text-[#B91C1C] disabled:cursor-not-allowed disabled:opacity-40" @click="runAction('delete_row')">- Baris</button>
        <button type="button" :disabled="busy" class="cursor-pointer rounded-full border border-[#DCE3E1] bg-white px-2.5 py-0.5 text-[11px] font-medium text-[#14111C] hover:border-[#0F766E] hover:text-[#0F766E] disabled:cursor-not-allowed disabled:opacity-40" @click="runAction('add_col')">+ Kolom</button>
        <button type="button" :disabled="busy || colCount <= 1" class="cursor-pointer rounded-full border border-[#DCE3E1] bg-white px-2.5 py-0.5 text-[11px] font-medium text-[#4B4757] hover:border-[#EF4444] hover:text-[#B91C1C] disabled:cursor-not-allowed disabled:opacity-40" @click="runAction('delete_col')">- Kolom</button>
      </div>
    </div>
    <div class="overflow-x-auto rounded-[6px]">
      <table class="w-full border-collapse text-[13px] text-[#14111C]">
        <colgroup v-if="block.colWidthsPct?.length">
          <col v-for="(w, ci) in block.colWidthsPct" :key="ci" :style="{ width: `${w}%` }" />
        </colgroup>
        <tbody>
          <tr v-for="(row, ri) in rows" :key="ri">
            <component
              :is="cell.isHeader ? 'th' : 'td'"
              v-for="(cell, ci) in row"
              :key="`${ri}-${ci}`"
              :colspan="cell.colspan > 1 ? cell.colspan : undefined"
              :style="cell.bgHex ? { backgroundColor: cell.bgHex } : undefined"
              class="border border-[#CBD5E1] px-2.5 py-1.5 text-left align-top transition-colors"
              :class="[
                cell.isHeader && !cell.bgHex ? 'bg-[#F8FAFC] font-semibold' : cell.isHeader ? 'font-semibold' : '',
                canEdit && !isEditingCell(cell, ri, ci) ? 'cursor-pointer hover:bg-[#EBF8F6]/50' : '',
              ]"
              @click="startEdit(cell, ri, ci)"
            >
              <div v-if="isEditingCell(cell, ri, ci)" class="space-y-1.5" @click.stop>
                <textarea
                  ref="inputRef"
                  v-model="draft"
                  rows="2"
                  :disabled="busy"
                  aria-label="Sunting isi sel tabel"
                  class="w-full min-w-[120px] rounded border border-[#0F766E] bg-white px-2 py-1 text-[12.5px] font-normal text-[#14111C] focus:outline-none focus:ring-1 focus:ring-[#0F766E]"
                  @keydown.enter.exact.prevent="saveCell"
                  @keydown.esc.prevent="cancelEdit"
                />
                <div class="flex items-center gap-1.5">
                  <button type="button" :disabled="busy" class="vt-btn-dark rounded-full px-2.5 py-0.5 text-[11px] font-medium disabled:opacity-50" @click="saveCell">Simpan</button>
                  <button type="button" :disabled="busy" class="vt-btn-light rounded-full px-2.5 py-0.5 text-[11px] font-medium disabled:opacity-50" @click="cancelEdit">Batal</button>
                </div>
              </div>
              <div v-else-if="cell.html" class="leading-snug" v-html="cell.html" />
              <span v-else class="leading-snug">{{ cell.text || "\u00A0" }}</span>
            </component>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
