<script setup lang="ts">
import type { Editor } from "@tiptap/vue-3";

const props = defineProps<{ editor: Editor | undefined; compact?: boolean }>();

const ACTIVE = "bg-[#EBF8F6] text-[#0F766E] border-[#CBE6E1]";
const IDLE = "border-transparent text-[#4B4757] hover:bg-[#F4F5F6] hover:text-[#14111C]";

function btnCls(active?: boolean): string {
  const sz = props.compact ? "h-7 min-w-[28px] px-1.5 text-[12px]" : "h-8 min-w-[32px] px-2 text-[12.5px]";
  return `inline-flex items-center justify-center rounded-lg border font-semibold transition-colors disabled:opacity-35 disabled:pointer-events-none focus:outline-none focus-visible:ring-2 focus-visible:ring-[#0F766E] ${sz} ${active ? ACTIVE : IDLE}`;
}

const alignItems = [
  { key: "left", label: "Rata kiri", paths: ["M3 6h18", "M3 12h12", "M3 18h16"] },
  { key: "center", label: "Rata tengah", paths: ["M3 6h18", "M6 12h12", "M4 18h16"] },
  { key: "right", label: "Rata kanan", paths: ["M3 6h18", "M9 12h12", "M5 18h16"] },
  { key: "justify", label: "Rata kiri-kanan", paths: ["M3 6h18", "M3 12h18", "M3 18h18"] },
] as const;

const headings = [1, 2, 3] as const;
</script>

<template>
  <div role="toolbar" aria-label="Alat pemformatan teks" class="flex flex-wrap items-center border-b border-[#E8ECEB] bg-[#FAFBFB] rounded-t-2xl" :class="compact ? 'gap-0.5 px-2 py-1.5' : 'gap-1 px-3 py-2'">
    <button type="button" aria-label="Urungkan" title="Urungkan" :disabled="!editor?.can().undo()" :class="btnCls(false)" @click="editor?.chain().focus().undo().run()">
      <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path d="M9 14 4 9l5-5" /><path d="M4 9h10.5a5.5 5.5 0 0 1 5.5 5.5a5.5 5.5 0 0 1-5.5 5.5H11" />
      </svg>
    </button>
    <button type="button" aria-label="Ulangi" title="Ulangi" :disabled="!editor?.can().redo()" :class="btnCls(false)" @click="editor?.chain().focus().redo().run()">
      <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path d="m15 14 5-5-5-5" /><path d="M20 9H9.5A5.5 5.5 0 0 0 4 14.5A5.5 5.5 0 0 0 9.5 20H13" />
      </svg>
    </button>

    <span class="mx-1 h-5 w-px bg-[#E8ECEB]" aria-hidden="true" />

    <button type="button" aria-label="Paragraf normal" title="Paragraf normal" :class="btnCls(editor?.isActive('paragraph'))" @click="editor?.chain().focus().setParagraph().run()">N</button>
    <button v-for="lvl in headings" :key="lvl" type="button" :aria-label="`Judul ${lvl}`" :title="`Judul ${lvl}`" :class="btnCls(editor?.isActive('heading', { level: lvl }))" @click="editor?.chain().focus().toggleHeading({ level: lvl }).run()">
      H{{ lvl }}
    </button>

    <span class="mx-1 h-5 w-px bg-[#E8ECEB]" aria-hidden="true" />

    <button type="button" aria-label="Tebal" title="Tebal" :class="btnCls(editor?.isActive('bold'))" @click="editor?.chain().focus().toggleBold().run()">
      <span class="font-bold">B</span>
    </button>
    <button type="button" aria-label="Miring" title="Miring" :class="btnCls(editor?.isActive('italic'))" @click="editor?.chain().focus().toggleItalic().run()">
      <span class="italic font-serif">I</span>
    </button>
    <button type="button" aria-label="Garis bawah" title="Garis bawah" :class="btnCls(editor?.isActive('underline'))" @click="editor?.chain().focus().toggleUnderline().run()">
      <span class="underline">U</span>
    </button>

    <span class="mx-1 h-5 w-px bg-[#E8ECEB]" aria-hidden="true" />

    <button type="button" aria-label="Daftar poin" title="Daftar poin" :class="btnCls(editor?.isActive('bulletList'))" @click="editor?.chain().focus().toggleBulletList().run()">
      <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01" />
      </svg>
    </button>
    <button type="button" aria-label="Daftar bernomor" title="Daftar bernomor" :class="btnCls(editor?.isActive('orderedList'))" @click="editor?.chain().focus().toggleOrderedList().run()">
      <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path d="M10 6h11M10 12h11M10 18h11M4 6h1v4M4 10h2M6 18H4c0-1 2-2 2-3s-1-1.5-2-1" />
      </svg>
    </button>

    <span class="mx-1 h-5 w-px bg-[#E8ECEB]" aria-hidden="true" />

    <button v-for="al in alignItems" :key="al.key" type="button" :aria-label="al.label" :title="al.label" :class="btnCls(editor?.isActive({ textAlign: al.key }))" @click="editor?.chain().focus().setTextAlign(al.key).run()">
      <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path v-for="(d, i) in al.paths" :key="i" :d="d" />
      </svg>
    </button>

    <span class="mx-1 h-5 w-px bg-[#E8ECEB]" aria-hidden="true" />

    <template v-if="!compact">
      <button
        type="button"
        aria-label="Sisipkan tabel 3x3"
        title="Sisipkan tabel 3x3"
        :class="btnCls(editor?.isActive('table'))"
        @click="editor?.chain().focus().insertTable({ rows: 3, cols: 3, withHeaderRow: true }).run()"
      >
        Tabel
      </button>
      <span class="mx-1 h-5 w-px bg-[#E8ECEB]" aria-hidden="true" />
    </template>

    <button type="button" aria-label="Hapus pemformatan" title="Hapus pemformatan" :class="btnCls(false)" @click="editor?.chain().focus().unsetAllMarks().clearNodes().run()">
      <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path d="m7 21-4.3-4.3c-1-1-1-2.5 0-3.4l9.6-9.6c1-1 2.5-1 3.4 0l5.6 5.6c1 1 1 2.5 0 3.4L13 21" />
        <path d="M22 21H7M5 11l9 9" />
      </svg>
    </button>
  </div>
</template>
