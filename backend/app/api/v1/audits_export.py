from __future__ import annotations

import csv
import io
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.security import sanitize_csv_formula
from app.models.audit import AuditReport, AuditTask
from app.models.document import Document
from app.models.user import User
from app.services.pdf_history_service import generate_history_pdf

router = APIRouter(prefix="/audits", tags=["Audits"])


def _unpack_history_row(row: Any) -> tuple[AuditTask, str | None, Any]:
    if isinstance(row, AuditTask):
        return row, getattr(row, "document_title", None), getattr(row, "score_composite", None)
    return row[0], row[1], row[2]


async def _fetch_user_history_rows(db: AsyncSession, user_id: Any) -> list[Any]:
    stmt = (
        select(AuditTask, Document.original_filename, AuditReport.score_composite)
        .outerjoin(Document, AuditTask.document_id == Document.id)
        .outerjoin(AuditReport, AuditReport.audit_task_id == AuditTask.id)
        .where(AuditTask.user_id == user_id)
        .order_by(AuditTask.created_at.desc())
        .limit(5000)
    )
    return (await db.execute(stmt)).all()


@router.get("/history/export-csv")
async def export_audit_history_csv(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rows = await _fetch_user_history_rows(db, current_user.id)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Task ID", "Nama Berkas", "Kedalaman", "Status",
        "Skor Komposit (%)", "Progres (%)", "Waktu Mulai", "Waktu Selesai",
    ])
    for row in rows:
        task, doc_name, score = _unpack_history_row(row)
        started_at = task.started_at.isoformat() if task.started_at else ""
        completed_at = task.completed_at.isoformat() if task.completed_at else ""
        writer.writerow([
            sanitize_csv_formula(str(task.id)),
            sanitize_csv_formula(doc_name or str(task.document_id)),
            sanitize_csv_formula(task.audit_depth),
            sanitize_csv_formula(task.status),
            sanitize_csv_formula(f"{score:.1f}" if score is not None else ""),
            sanitize_csv_formula(task.progress_pct),
            sanitize_csv_formula(started_at),
            sanitize_csv_formula(completed_at),
        ])
    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="Riwayat_Audit_Lexik.csv"'},
    )


@router.get("/history/export-pdf")
async def export_audit_history_pdf(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    raw_rows = await _fetch_user_history_rows(db, current_user.id)
    pdf_rows = []
    for row in raw_rows:
        task, doc_name, score = _unpack_history_row(row)
        pdf_rows.append({
            "filename": doc_name or str(task.document_id),
            "audit_depth": task.audit_depth,
            "status": task.status,
            "score_composite": float(score) if score is not None else None,
            "created_at": getattr(task, "created_at", None) or getattr(task, "started_at", None),
        })
    user_name = getattr(current_user, "full_name", None) or getattr(current_user, "email", "Pengguna")
    user_email = getattr(current_user, "email", "-")
    pdf_bytes = generate_history_pdf(
        user_name=user_name,
        user_email=user_email,
        rows=pdf_rows,
        generated_at=datetime.now(timezone.utc),
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="Riwayat_Audit_Lexik.pdf"'},
    )
