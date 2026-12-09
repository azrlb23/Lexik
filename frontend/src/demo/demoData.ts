import type { AuditReport, AuditTask, DocumentItem, Invoice, SourcePreviewData, TokenWallet, User } from "../types";

export const DEMO_TOKEN = "lexik-imk-demo-token";

export const DEMO_USER: User = {
  id: "demo-user-001",
  full_name: "Pengguna Demo IMK",
  email: "demo.imk@lexic.tech",
  role: "PREMIUM",
  is_active: true,
  created_at: "2026-11-01T08:00:00Z",
  token_balance: 45,
  ai_trial_remaining: 3,
  ai_chat_allowance_remaining: 20,
  email_verified: true,
};

const SAMPLE_TEXT =
  "Transformasi digital di perguruan tinggi menuntut sistem evaluasi akademik yang transparan dan akurat. " +
  "Pemeriksaan kemiripan teks berbasis algoritma Winnowing mampu mendeteksi salinan leksikal secara cepat dan deterministik. " +
  "Pendekatan semantik menggunakan model bahasa multilingual memungkinkan identifikasi parafrase lintas struktur kalimat. " +
  "Pola penulisan yang terlalu seragam dengan variasi panjang kalimat rendah sering mengindikasikan generasi teks otomatis. " +
  "Penggunaan kutipan yang tepat serta penyusunan ulang gagasan secara mandiri tetap menjadi kunci integritas ilmiah.";

const s1 = SAMPLE_TEXT.indexOf("Pemeriksaan kemiripan");
const e1 = s1 + "Pemeriksaan kemiripan teks berbasis algoritma Winnowing mampu mendeteksi salinan leksikal secara cepat dan deterministik.".length;
const s2 = SAMPLE_TEXT.indexOf("Pendekatan semantik");
const e2 = s2 + "Pendekatan semantik menggunakan model bahasa multilingual memungkinkan identifikasi parafrase lintas struktur kalimat.".length;
const s3 = SAMPLE_TEXT.indexOf("Pola penulisan");
const e3 = s3 + "Pola penulisan yang terlalu seragam dengan variasi panjang kalimat rendah sering mengindikasikan generasi teks otomatis.".length;
const s4 = SAMPLE_TEXT.indexOf("Penggunaan kutipan");
const e4 = SAMPLE_TEXT.length;

export const DEMO_REPORT: AuditReport = {
  id: "demo-report-001",
  audit_task_id: "demo-task-001",
  verification_uuid: "demo-uuid-2026-imk",
  score_lexical: 28,
  score_semantic: 42,
  score_stylometric: 18,
  score_composite: 31,
  document_title: "Bab_1_Pendahuluan_Skripsi_Demo.docx",
  document_text: SAMPLE_TEXT,
  user_name: DEMO_USER.full_name,
  coverage: "FULL",
  generated_at: "2026-12-09T09:00:00Z",
  matched_sources: [
    { corpus_doc_id: "src-001", title: "Jurnal Informatika Nusantara Vol. 8 (2025)", category: "Jurnal", contribution_pct: 18 },
    { corpus_doc_id: "src-002", title: "Prosiding Seminar Nasional Komputasi (2024)", category: "Prosiding", contribution_pct: 13 },
  ],
  heatmap_annotations: [
    {
      sentence_id: "sent-1", start: s1, end: e1, tier: "T1", color: "RED", similarity: 86,
      source_title: "Jurnal Informatika Nusantara Vol. 8 (2025)", source_category: "Jurnal", corpus_doc_id: "src-001",
      text_snippet: SAMPLE_TEXT.slice(s1, e1),
      matched_source_text: "Deteksi kemiripan teks memakai algoritma Winnowing dapat menemukan salinan leksikal secara cepat.",
      reason: "Kecocokan leksikal tinggi pada frasa kunci metode Winnowing.",
    },
    {
      sentence_id: "sent-2", start: s2, end: e2, tier: "T2", color: "ORANGE", similarity: 78,
      source_title: "Prosiding Seminar Nasional Komputasi (2024)", source_category: "Prosiding", corpus_doc_id: "src-002",
      text_snippet: SAMPLE_TEXT.slice(s2, e2),
      matched_source_text: "Model embedding multilingual efektif menangkap kesamaan makna meski susunan kata diubah.",
      reason: "Kemiripan makna semantik dengan literatur rujukan.",
    },
    {
      sentence_id: "sent-3", start: s3, end: e3, tier: "T3", color: "YELLOW", similarity: 64,
      text_snippet: SAMPLE_TEXT.slice(s3, e3),
      ai_flag: true, ai_score: 72, ai_reason: "Variasi panjang kalimat (burstiness) rendah.",
      reason: "Anomali stilometri terindikasi pola penulisan seragam.",
    },
    {
      sentence_id: "sent-4", start: s4, end: e4, tier: "T1", color: "RESOLVED_GREEN", similarity: 12,
      text_snippet: SAMPLE_TEXT.slice(s4, e4), is_modified: true,
      reason: "Kalimat sudah diperbaiki dan diverifikasi ulang.",
    },
  ],
};

export const DEMO_TASKS: AuditTask[] = [
  {
    id: "demo-task-001", task_id: "demo-task-001", document_id: "demo-doc-001",
    audit_depth: "FULL", status: "SUCCESS", progress_pct: 100, current_stage: "Selesai",
    created_at: "2026-12-09T08:55:00Z", completed_at: "2026-12-09T09:00:00Z",
    document_title: "Bab_1_Pendahuluan_Skripsi_Demo.docx", score_composite: 31,
  },
];

export const DEMO_DOCUMENTS: DocumentItem[] = [
  {
    id: "demo-doc-001", user_id: DEMO_USER.id, original_filename: "Bab_1_Pendahuluan_Skripsi_Demo.docx",
    file_size_bytes: 48200, mime_type: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    word_count: 1420, status: "READY", created_at: "2026-12-09T08:54:00Z",
  },
];

export const DEMO_WALLET: TokenWallet = { id: "wallet-demo", balance: 45, updated_at: "2026-12-09T08:00:00Z" };

export const DEMO_INVOICES: Invoice[] = [
  {
    id: "inv-001", order_id: "LEXIK-DEMO-2026", package_name: "Paket Skripsi Pro (50 Token)",
    token_amount: 50, gross_amount: 65000, payment_method: "QRIS", status: "PAID",
    paid_at: "2026-12-01T10:00:00Z", expires_at: "2026-12-02T10:00:00Z", created_at: "2026-12-01T09:55:00Z",
  },
];

export const DEMO_SOURCE_PREVIEW: SourcePreviewData = {
  title: "Jurnal Informatika Nusantara Vol. 8 (2025)",
  category: "Jurnal",
  source_type: "CORPUS",
  full_text: "Deteksi kemiripan teks memakai algoritma Winnowing dapat menemukan salinan leksikal secara cepat dan akurat pada naskah akademik.",
  matched_highlights: [{
    sentence_text: SAMPLE_TEXT.slice(s1, e1),
    matched_source_text: "Deteksi kemiripan teks memakai algoritma Winnowing dapat menemukan salinan leksikal secara cepat.",
    similarity: 86, tier: "T1",
  }],
};
