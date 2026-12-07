from __future__ import annotations

import asyncio
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_user, get_current_writer
from app.core.database import get_db
from app.core.rate_limiter import rate_limiter
from app.engine.tier3_patterns import detect_sentence_ai_signals
from app.models.audit import AuditReport, AuditSentence, AuditTask
from app.models.user import User
from app.schemas.common import APIResponse
from app.schemas.report_blocks import BlockPatchRequest, BlockResetRequest, TableActionRequest
from app.services.block_rescore_service import rescore_edited_block, reset_sentences_for_text
from app.services.html_document_service import html_to_plain_text, sanitize_editor_html
from app.services.ooxml_block_locator import build_single_table_block, load_paginated_blocks, patch_block_in_docx, read_table_cell_text, restore_single_block_from_source
from app.services.ooxml_table_mutator import mutate_table_structure, update_table_cell
from app.services.ooxml_toc_guard import mark_update_fields_if_safe
from app.services.paraphrase_recheck import recheck_replacement
from app.services.report_view_helper import check_report_authorization
from app.services.working_docx_store import ensure_working_docx, original_source_path, reset_working_docx

router = APIRouter(tags=["Reports & Verification"])


async def _load_report(db: AsyncSession, report_id: uuid.UUID, user: User, lock: bool = False) -> AuditReport:
    stmt = select(AuditReport).options(
        selectinload(AuditReport.audit_task).selectinload(AuditTask.document),
        selectinload(AuditReport.audit_task).selectinload(AuditTask.user),
        selectinload(AuditReport.audit_task).selectinload(AuditTask.sentences),
    ).where((AuditReport.id == report_id) | (AuditReport.audit_task_id == report_id))
    report = (await db.execute(stmt.with_for_update() if lock else stmt)).scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Audit report not found")
    check_report_authorization(report, user, allow_free=True)
    return report


async def _load_sentences(db: AsyncSession, report: AuditReport) -> list[AuditSentence]:
    stmt = select(AuditSentence).where(AuditSentence.audit_task_id == report.audit_task_id).order_by(AuditSentence.sentence_index.asc())
    return list((await db.execute(stmt)).scalars().all()) or (list(report.audit_task.sentences) if (report.audit_task and report.audit_task.sentences) else [])


def _require_working(report: AuditReport):
    working_path = ensure_working_docx(report)
    if working_path is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Working DOCX not available")
    return working_path


@router.get("/reports/{report_id}/blocks")
async def get_report_blocks(
    report_id: uuid.UUID, page: int = Query(default=1, ge=1), page_size: int = Query(default=25, ge=1, le=200),
    current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db),  # noqa: B008
):
    report = await _load_report(db, report_id, current_user)
    working_path = ensure_working_docx(report)
    if working_path is None:
        return APIResponse(data={"report_id": report.id, "page": page, "total_pages": 1, "total_blocks": 0, "has_working_docx": False, "default_font": None, "headers": [], "footers": [], "blocks": []})
    sentences = list(report.audit_task.sentences) if (report.audit_task and report.audit_task.sentences) else []
    return APIResponse(data=await asyncio.to_thread(load_paginated_blocks, working_path, report.id, report.heatmap_annotations or [], sentences, page, page_size))


@router.patch("/reports/{report_id}/blocks/{block_id}")
async def patch_report_block(
    report_id: uuid.UUID, block_id: str, payload: BlockPatchRequest,
    current_user: User = Depends(get_current_writer), db: AsyncSession = Depends(get_db),  # noqa: B008
):
    report = await _load_report(db, report_id, current_user, lock=True)
    if not (await rate_limiter.check(f"recheck_daily:{current_user.id}", limit=60, window_s=86400))[0]:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Batas harian pemeriksaan ulang editor tercapai.")
    clean_html = sanitize_editor_html(payload.html)
    clean_splits = [sanitize_editor_html(p) for p in (payload.split_paragraphs or []) if p and p.strip()]
    new_plain = "\n".join(html_to_plain_text(p) for p in clean_splits).strip() if len(clean_splits) > 1 else html_to_plain_text(clean_html).strip()
    if not new_plain:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Konten blok tidak boleh kosong.")
    if not (verdict := await asyncio.to_thread(recheck_replacement, new_plain)).passed:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"PARAPHRASE_TOO_SIMILAR: {verdict.reason}")
    signals = await asyncio.to_thread(detect_sentence_ai_signals, new_plain[:5000])
    old_text, patched = await asyncio.to_thread(patch_block_in_docx, _require_working(report), block_id, clean_html, clean_splits or None)
    if not patched:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Block {block_id} not found")
    rescore = rescore_edited_block(old_text, new_plain, await _load_sentences(db, report), report)
    await db.commit()
    return APIResponse(message="Block updated", data={
        "block_id": block_id, "text": new_plain, "html": clean_html, "plagiarism_passed": True,
        "ai_warning": bool(signals), "ai_reason": (signals[0][2] if signals else None), "new_composite_score": rescore["new_composite_score"],
    })


@router.post("/reports/{report_id}/tables/{block_id}")
async def mutate_report_table(
    report_id: uuid.UUID, block_id: str, payload: TableActionRequest,
    current_user: User = Depends(get_current_writer), db: AsyncSession = Depends(get_db),  # noqa: B008
):
    if not block_id.startswith("body:tbl:") or not block_id[9:].isdigit():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid table block_id")
    tbl_idx, report = int(block_id[9:]), await _load_report(db, report_id, current_user, lock=True)
    working_path = _require_working(report)
    if payload.action == "update_cell":
        if payload.row_idx is None or payload.col_idx is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="row_idx dan col_idx wajib diisi.")
        clean_html = sanitize_editor_html(payload.html or "")
        cell_plain = html_to_plain_text(clean_html).strip()
        if len(cell_plain) >= 25 and not (verdict := await asyncio.to_thread(recheck_replacement, cell_plain)).passed:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"PARAPHRASE_TOO_SIMILAR: {verdict.reason}")
        old_cell = await asyncio.to_thread(read_table_cell_text, working_path, tbl_idx, payload.row_idx, payload.col_idx)
        if not await asyncio.to_thread(update_table_cell, working_path, tbl_idx, payload.row_idx, payload.col_idx, clean_html):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Table or cell not found")
        rescore_edited_block(old_cell, cell_plain, await _load_sentences(db, report), report)
        await db.commit()
    elif not await asyncio.to_thread(mutate_table_structure, working_path, tbl_idx, payload.action, int(payload.index or 0)):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Table mutation failed or out of bounds")
    await asyncio.to_thread(mark_update_fields_if_safe, working_path)
    return APIResponse(message="Table updated", data=await asyncio.to_thread(build_single_table_block, working_path, tbl_idx))


@router.post("/reports/{report_id}/reset")
async def reset_report_blocks(
    report_id: uuid.UUID, payload: Optional[BlockResetRequest] = None,
    current_user: User = Depends(get_current_writer), db: AsyncSession = Depends(get_db),  # noqa: B008
):
    report = await _load_report(db, report_id, current_user, lock=True)
    all_sentences, bid = await _load_sentences(db, report), (payload.block_id if payload else None)
    if not bid:
        await asyncio.to_thread(reset_working_docx, report)
        reset_sentences_for_text(report, all_sentences, None)
        await db.commit()
        return APIResponse(message="Working document reset", data={"report_id": report.id, "reset": "full", "block_id": None})
    working_path, src_path = _require_working(report), original_source_path(report)
    if src_path is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source document not available for reset")
    work_text, orig_text, ok = await asyncio.to_thread(restore_single_block_from_source, working_path, src_path, bid)
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Block {bid} not found")
    reset_sentences_for_text(report, all_sentences, work_text or orig_text)
    await db.commit()
    return APIResponse(message="Block reset", data={"report_id": report.id, "reset": "block", "block_id": bid, "text": orig_text})
