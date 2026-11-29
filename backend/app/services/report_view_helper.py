from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import HTTPException, Response, status
from sqlalchemy import select

from app.core.config import settings
from app.models.audit import AuditReport, AuditTask
from app.models.document import Document
from app.models.user import User
from app.schemas.audit import AuditVerificationResponse
from app.schemas.common import APIResponse
from app.services.pdf_certificate_service import clean_pdf_filename, generate_pdf_certificate
from app.services.report_coverage_view import coverage_fields, ensure_certificate_allowed, mask_person_name


def _mask_filename(filename: str | None) -> str:
    raw = (filename or "Naskah").strip()
    if "." in raw:
        stem, ext = raw.rsplit(".", 1)
        prefix = stem[:4] if len(stem) > 4 else stem[:2]
        return f"{prefix}***.{ext}"
    prefix = raw[:4] if len(raw) > 4 else raw[:2]
    return f"{prefix}***"


def check_report_authorization(report: AuditReport, current_user: User, allow_free: bool = True) -> None:
    """Hanya pemilik laporan yang boleh membaca isinya; ADMIN tidak punya akses ke isi naskah."""
    task = report.audit_task
    owner_id = task.user_id if task and task.user_id else (task.user.id if task and task.user else None)
    if owner_id is None or str(owner_id) != str(current_user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden: You do not have permission to access this report")
    if not allow_free and (getattr(current_user, "role", None) or "").upper() == "FREE":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden: Free users cannot download official PDF certificates.")


def build_report_pdf_response(report: AuditReport, current_user: User | None = None) -> Response:
    if current_user is not None and (getattr(current_user, "role", None) or "").upper() == "FREE":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden: Free users cannot download official PDF certificates.")
    cert_notes = ensure_certificate_allowed(report)
    doc_title = report.document_title or "Naskah"
    pdf_bytes = generate_pdf_certificate(
        report_id=str(report.id),
        verification_uuid=str(report.verification_uuid),
        document_title=doc_title,
        user_name=report.user_name or "Pengguna VeriText",
        generated_at=report.generated_at or datetime.now(timezone.utc),  # noqa: UP017
        score_composite=float(report.score_composite or 0.0),
        score_lexical=float(report.score_lexical or 0.0),
        score_semantic=float(report.score_semantic or 0.0),
        score_stylometric=float(report.score_stylometric or 0.0),
        matched_sources=report.matched_sources or [],
        heatmap_annotations=report.heatmap_annotations or [],
        verify_base_url=settings.FRONTEND_URL.rstrip("/"),
        **cert_notes,
    )
    filename = clean_pdf_filename(doc_title)
    return Response(content=pdf_bytes, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{filename}"', "Cache-Control": "no-cache"})


async def lookup_verification_data(verification_uuid: str, db) -> APIResponse[AuditVerificationResponse]:
    try:
        p_uuid = verification_uuid if isinstance(verification_uuid, uuid.UUID) else uuid.UUID(str(verification_uuid).strip())
    except (ValueError, AttributeError):
        return APIResponse(
            success=False,
            message="Sertifikat tidak ditemukan atau tidak valid",
            data=AuditVerificationResponse(is_valid=False, verification_uuid=str(verification_uuid), message="Format kode sertifikat tidak valid. Harap gunakan format UUID v4 yang sah."),
        )

    stmt = (
        select(AuditReport, AuditTask, Document, User)
        .join(AuditTask, AuditReport.audit_task_id == AuditTask.id)
        .join(Document, AuditTask.document_id == Document.id)
        .join(User, AuditTask.user_id == User.id)
        .where(AuditReport.verification_uuid == p_uuid)
    )
    result = (await db.execute(stmt)).first()
    if not result:
        return APIResponse(
            success=False,
            message="Sertifikat tidak ditemukan atau tidak valid",
            data=AuditVerificationResponse(is_valid=False, verification_uuid=str(verification_uuid), message="Dokumen ini tidak terdaftar atau telah dihapus."),
        )

    report, task, doc, user = result
    if doc.deleted_at is not None or doc.status == "DELETED":
        return APIResponse(
            success=False,
            message="Dokumen terkait telah dihapus oleh pemilik",
            data=AuditVerificationResponse(is_valid=False, verification_uuid=str(verification_uuid), message="Sertifikat kedaluwarsa karena data naskah telah dihapus permanen."),
        )

    return APIResponse(
        message="Sertifikat Terverifikasi Asli",
        data=AuditVerificationResponse(
            is_valid=True,
            verification_uuid=str(verification_uuid),
            document_title=_mask_filename(doc.original_filename),
            user_name=mask_person_name(user.full_name),
            **coverage_fields(task, report.heatmap_annotations),
            audit_date=report.generated_at,
            score_composite=float(report.score_composite) if report.score_composite else 0.0,
            tier_scores={
                "lexical": float(report.score_lexical) if report.score_lexical else 0.0,
                "semantic": float(report.score_semantic) if report.score_semantic else 0.0,
                "stylometric": float(report.score_stylometric) if report.score_stylometric else 0.0,
            },
            message="Sertifikat Terverifikasi Asli oleh Mesin Hybrid VeriText AI",
        ),
    )


def _enrich_corpus_quote(item: dict) -> None:
    from app.engine.reference_corpus import BUILTIN_REFERENCE_CORPUS

    title = str(item.get("source_title") or "").strip().lower()
    doc = next((d for d in BUILTIN_REFERENCE_CORPUS if str(d.get("title", "")).strip().lower() == title), None)
    if not doc:
        return
    ref_words = {w.lower().strip(".,;:!?()[]") for w in str(item.get("text_snippet") or "").split() if len(w) >= 3}
    sents = [s.strip() for s in str(doc.get("text") or "").split(".") if len(s.strip()) >= 15]
    if not sents:
        return
    best = max(sents, key=lambda s: len(ref_words.intersection(w.lower().strip(".,;:!?()[]") for w in s.split())))
    item["matched_source_text"] = (best + ".")[:400]
    item.setdefault("source_category", doc.get("category") or "Bank Korpus")


def attach_sentence_ids(annotations: list, sentences) -> list:
    """Menambahkan sentence_id ke tiap anotasi berdasarkan rentang karakter agar parafrase dapat menargetkan kalimat."""
    spans = sorted(((x.start_char, x.end_char, str(x.id)) for x in sentences), key=lambda t: t[0])
    result = []
    for anno in annotations:
        item = dict(anno) if isinstance(anno, dict) else anno
        if isinstance(item, dict):
            if not item.get("sentence_id"):
                start = int(item.get("start", 0))
                hit = next((sid for lo, hi, sid in spans if lo <= start < max(hi, lo + 1)), None)
                if hit:
                    item["sentence_id"] = hit
            if item.get("tier") in ("T1", "T2") and not item.get("matched_source_text") and item.get("source_title"):
                _enrich_corpus_quote(item)
        result.append(item)
    return result
