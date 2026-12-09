import {
  DEMO_DOCUMENTS, DEMO_INVOICES, DEMO_REPORT, DEMO_SOURCE_PREVIEW, DEMO_TASKS, DEMO_TOKEN, DEMO_USER, DEMO_WALLET,
} from "./demoData";

function ok(data: unknown, message = "OK") {
  return { status: 200, body: { data, message } };
}

export function resolveDemoRoute(method: string, rawUrl: string, payload: unknown) {
  const m = method.toUpperCase();
  const path = rawUrl.replace(/^\/api\/v1/, "").split("?")[0];

  if (m === "POST" && (path === "/auth/login" || path === "/auth/register" || path === "/auth/google/exchange")) {
    return ok({ access_token: DEMO_TOKEN, user: DEMO_USER });
  }
  if (m === "GET" && path === "/auth/me") return ok(DEMO_USER);
  if (m === "PATCH" && path === "/auth/profile") return ok(DEMO_USER);
  if (m === "POST" && path.startsWith("/auth/")) return ok({ sent: true });

  if (m === "POST" && path === "/documents/estimate") {
    return ok({ filename: "Naskah_Demo.docx", word_count: 1420, estimated_tokens: 1, can_afford: true });
  }
  if (m === "POST" && path === "/documents/upload") {
    return ok({ document_id: "demo-doc-001", task_id: "demo-task-001", original_filename: "Naskah_Demo.docx", message: "Unggah simulasi berhasil" });
  }
  if (m === "GET" && path === "/documents") return ok({ items: DEMO_DOCUMENTS, total: DEMO_DOCUMENTS.length, page: 1, limit: 20 });
  if (m === "GET" && path.startsWith("/documents/")) return ok(DEMO_DOCUMENTS[0]);
  if (m === "DELETE" && path.startsWith("/documents/")) return ok({ deleted: true });

  if (m === "POST" && path === "/audits") return ok(DEMO_TASKS[0]);
  if (m === "GET" && path === "/audits/tasks") return ok({ items: DEMO_TASKS, total: DEMO_TASKS.length, page: 1, pages: 1 });
  if (m === "GET" && path === "/audits/history") return ok({ items: DEMO_TASKS, total: DEMO_TASKS.length });
  if (m === "GET" && path.endsWith("/status")) return ok(DEMO_TASKS[0]);
  if (m === "POST" && path.endsWith("/cancel")) return ok({ cancelled: true });

  if (m === "GET" && path.endsWith("/source-preview")) return ok(DEMO_SOURCE_PREVIEW);
  if (m === "GET" && path.endsWith("/blocks")) return ok({ blocks: [], editable: false, mode: "DEMO" });
  if (m === "GET" && path.startsWith("/reports/")) return ok(DEMO_REPORT);

  if (m === "POST" && path === "/chat/paraphrase") {
    const body = (payload && typeof payload === "object" ? payload : {}) as { text?: string };
    const base = body.text || "Kalimat asli hasil pemeriksaan.";
    return ok({
      variations: [
        { style: "Akademik Formal", text: `Versi parafrase akademik: ${base}`, predicted_similarity: 14 },
        { style: "Ringkas & Lugas", text: `Versi ringkas: ${base}`, predicted_similarity: 18 },
        { style: "Parafrase Struktural", text: `Alternatif struktur kalimat: ${base}`, predicted_similarity: 12 },
      ],
      ai_trial_remaining: 3,
      ai_chat_allowance_remaining: 19,
    });
  }
  if (m === "POST" && path === "/chat/apply-paraphrase") {
    return ok({ updated: true, new_score_composite: 24, status: "RESOLVED_GREEN" });
  }

  if (m === "GET" && path === "/billing/wallet") return ok(DEMO_WALLET);
  if (m === "GET" && path === "/billing/invoices") return ok(DEMO_INVOICES);
  if (m === "POST" && path === "/billing/topup") {
    return ok({ order_id: "LEXIK-DEMO-NEW", snap_token: "demo-snap", redirect_url: "" });
  }

  if (m === "GET" && path.startsWith("/verify/")) {
    return ok({
      valid: true, verification_uuid: "demo-uuid-2026-imk", document_title: DEMO_REPORT.document_title,
      user_name: DEMO_USER.full_name, score_composite: DEMO_REPORT.score_composite, generated_at: DEMO_REPORT.generated_at,
    });
  }

  return ok({});
}
