from __future__ import annotations

import asyncio
from pathlib import Path
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_writer
from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limiter import rate_limiter
from app.engine.tier3_patterns import detect_sentence_ai_signals
from app.models.audit import AuditReport, AuditTask
from app.models.user import User
from app.schemas.common import APIResponse
from app.services.document_html_extractor import verify_asset_sig
from app.services.html_document_service import html_to_plain_text, sanitize_editor_html, save_revised_html
from app.services.paraphrase_recheck import recheck_replacement
from app.services.report_view_helper import check_report_authorization

router = APIRouter(tags=["Reports & Verification"])


class DocumentContentUpdateRequest(BaseModel):
    html: str = Field(..., min_length=3, max_length=250000)
    changed_text: Optional[str] = Field(default=None, max_length=12000)


class DocumentContentUpdateResponse(BaseModel):
    report_id: uuid.UUID
    html: str
    plagiarism_passed: bool = True
    ai_warning: bool = False
    ai_reason: Optional[str] = None


def _recheck_chunks(plain_text: str) -> list[str]:
    stripped = plain_text.strip()
    if len(stripped) <= 3000:
        return [stripped]
    return [stripped[i : i + 2800] for i in range(0, min(len(stripped), 11200), 2800)]


@router.put("/reports/{report_id}/document-content", response_model=APIResponse[DocumentContentUpdateResponse])
async def update_report_document_content(
    report_id: uuid.UUID,
    payload: DocumentContentUpdateRequest,
    current_user: User = Depends(get_current_writer),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
):
    stmt = select(AuditReport).options(
        selectinload(AuditReport.audit_task).selectinload(AuditTask.document),
        selectinload(AuditReport.audit_task).selectinload(AuditTask.user),
    ).where((AuditReport.id == report_id) | (AuditReport.audit_task_id == report_id))
    report = (await db.execute(stmt)).scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Audit report not found")

    check_report_authorization(report, current_user, allow_free=True)
    allowed, _ = await rate_limiter.check(f"recheck_daily:{current_user.id}", limit=60, window_s=86400)
    if not allowed:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Batas harian pemeriksaan ulang editor tercapai.")

    clean_html = sanitize_editor_html(payload.html)
    plain = html_to_plain_text(clean_html)
    if len(plain.strip()) < 3:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Konten dokumen minimal 3 karakter.")

    target_text = payload.changed_text.strip() if payload.changed_text and payload.changed_text.strip() else plain
    for chunk in _recheck_chunks(target_text):
        verdict = await asyncio.to_thread(recheck_replacement, chunk)
        if not verdict.passed:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"PARAPHRASE_TOO_SIMILAR: {verdict.reason}")

    signals = await asyncio.to_thread(detect_sentence_ai_signals, target_text[:5000])
    data = DocumentContentUpdateResponse(
        report_id=report.id, html=save_revised_html(report.id, clean_html),
        plagiarism_passed=True, ai_warning=bool(signals), ai_reason=(signals[0][2] if signals else None),
    )
    return APIResponse(message="Document content updated", data=data)


@router.get("/reports/{report_id}/assets/{filename}")
async def get_report_asset(report_id: uuid.UUID, filename: str, sig: str = Query(default="")):
    if not verify_asset_sig(report_id, filename, sig):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid asset signature")
    fname = Path(filename).name
    if not fname or fname != filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid filename")
    base_dir = (Path(settings.UPLOAD_DIR) / f"{report_id}_assets").resolve()
    target = (base_dir / fname).resolve()
    if not target.is_relative_to(base_dir) or not target.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found")
    return FileResponse(path=str(target))
