<script setup lang="ts">
import { watch, onBeforeUnmount } from "vue";
import { useEditor, EditorContent } from "@tiptap/vue-3";
import StarterKit from "@tiptap/starter-kit";
import Underline from "@tiptap/extension-underline";
import TextAlign from "@tiptap/extension-text-align";
import { Table } from "@tiptap/extension-table";
import TableRow from "@tiptap/extension-table-row";
import TableHeader from "@tiptap/extension-table-header";
import TableCell from "@tiptap/extension-table-cell";
import Image from "@tiptap/extension-image";
import RichTextToolbar from "./RichTextToolbar.vue";

const props = withDefaults(
  defineProps<{
    modelValue: string;
    minHeight?: string;
    compact?: boolean;
    paperMode?: boolean;
    ariaLabel?: string;
  }>(),
  { minHeight: "160px", compact: false, paperMode: false, ariaLabel: "Editor teks kaya" }
);

const emit = defineEmits<{
  (e: "update:modelValue", html: string): void;
  (e: "update:plainText", text: string): void;
}>();

const editor = useEditor({
  content: props.modelValue || "",
  extensions: [
    StarterKit.configure({ heading: { levels: [1, 2, 3] }, underline: false }),
    Underline,
    TextAlign.configure({ types: ["heading", "paragraph"] }),
    Table.configure({ resizable: false }),
    TableRow,
    TableHeader,
    TableCell,
    Image,
  ],
  editorProps: {
    attributes: { role: "textbox", "aria-multiline": "true", "aria-label": props.ariaLabel },
  },
  onUpdate: ({ editor: ed }) => {
    emit("update:modelValue", ed.getHTML());
    emit("update:plainText", ed.getText({ blockSeparator: "\n\n" }));
  },
});

watch(
  () => props.modelValue,
  (val) => {
    if (editor.value && val !== editor.value.getHTML()) {
      editor.value.commands.setContent(val || "", { emitUpdate: false });
    }
  }
);

const focusPaper = (e: MouseEvent) => {
  if (e.target === e.currentTarget) editor.value?.commands.focus("end");
};

onBeforeUnmount(() => editor.value?.destroy());
</script>

<template>
  <div v-if="paperMode" :style="{ '--editor-min-h': minHeight }">
    <div class="sticky top-0 z-10 overflow-hidden rounded-t-[20px] border border-[#E8ECEB] bg-white [&>*]:border-b-0 [&>*]:bg-white">
      <RichTextToolbar :editor="editor" :compact="compact" />
    </div>
    <div class="rounded-b-[20px] border-x border-b border-[#E8ECEB] bg-[#EEF2F1] p-4 sm:p-8">
      <div
        class="paper-sheet mx-auto max-w-[794px] rounded-[6px] border border-[#DCE3E1] bg-white px-6 py-8 shadow-[0_6px_24px_rgba(20,17,28,0.08)] transition-colors focus-within:border-[#0F766E] sm:px-14 sm:py-12"
        @click="focusPaper"
      >
        <EditorContent :editor="editor" />
      </div>
    </div>
  </div>
  <div
    v-else
    class="overflow-hidden rounded-2xl border border-[#E8ECEB] bg-white transition-colors focus-within:border-[#0F766E] focus-within:ring-1 focus-within:ring-[#0F766E]"
    :style="{ '--editor-min-h': minHeight }"
  >
    <RichTextToolbar :editor="editor" :compact="compact" />
    <EditorContent :editor="editor" :class="compact ? 'px-3 py-2.5' : 'px-4 py-3.5'" />
  </div>
</template>

<style scoped>
:deep(.ProseMirror) {
  min-height: var(--editor-min-h, 160px);
  outline: none;
  color: #14111c;
  font-size: 14.5px;
  line-height: 1.65;
}
.paper-sheet :deep(.ProseMirror) {
  font-size: 15px;
  line-height: 1.82;
  letter-spacing: -0.005em;
}
:deep(.ProseMirror h1) { font-size: 1.5rem; font-weight: 700; line-height: 1.3; letter-spacing: -0.03em; margin: 0.75rem 0 0.4rem; }
:deep(.ProseMirror h2) { font-size: 1.25rem; font-weight: 600; line-height: 1.35; letter-spacing: -0.025em; margin: 0.65rem 0 0.35rem; }
:deep(.ProseMirror h3) { font-size: 1.08rem; font-weight: 600; line-height: 1.4; margin: 0.5rem 0 0.3rem; }
:deep(.ProseMirror p) { margin: 0 0 0.5rem; }
.paper-sheet :deep(.ProseMirror h1) { margin: 1.1rem 0 0.5rem; }
.paper-sheet :deep(.ProseMirror h2) { margin: 0.95rem 0 0.45rem; }
.paper-sheet :deep(.ProseMirror h3) { font-size: 15.5px; line-height: 1.55; margin: 0.85rem 0 0.35rem; }
.paper-sheet :deep(.ProseMirror p) { margin: 0 0 0.75rem; }
.paper-sheet :deep(.ProseMirror > *:first-child) { margin-top: 0; }
:deep(.ProseMirror p:last-child) { margin-bottom: 0; }
:deep(.ProseMirror ul) { list-style-type: disc; padding-left: 1.5rem; margin: 0.4rem 0; }
:deep(.ProseMirror ol) { list-style-type: decimal; padding-left: 1.5rem; margin: 0.4rem 0; }
.paper-sheet :deep(.ProseMirror ul),
.paper-sheet :deep(.ProseMirror ol) { margin: 0.6rem 0 0.75rem; }
:deep(.ProseMirror table) { width: 100%; border-collapse: collapse; margin: 1rem 0; font-size: 0.9rem; }
:deep(.ProseMirror th),
:deep(.ProseMirror td) { border: 1px solid #CBD5E1; padding: 0.5rem 0.65rem; text-align: left; vertical-align: top; }
:deep(.ProseMirror th) { background: #F8FAFC; font-weight: 600; }
:deep(.ProseMirror img) { max-width: 100%; height: auto; border-radius: 6px; margin: 0.75rem 0; }
</style>
