from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

try:
    from datetime import UTC
except ImportError:
    from datetime import timezone

    UTC = timezone.utc  # noqa: UP017

from sqlalchemy import select, update

from app.models.audit import AuditTask


def mark_task_processing(db: Any, task: AuditTask) -> bool:
    """Transisi atomik QUEUED -> PROCESSING; mengembalikan False jika status sudah berubah."""
    now = datetime.now(UTC)
    stage = "Tahap 1 - Ekstraksi struktur teks & segmentasi kalimat"
    if hasattr(db, "execute"):
        stmt = (
            update(AuditTask)
            .where(AuditTask.id == task.id, AuditTask.status == "QUEUED")
            .values(status="PROCESSING", started_at=now, progress_pct=15, current_stage=stage)
        )
        res = db.execute(stmt)
        if getattr(res, "rowcount", 0) == 0:
            db.rollback()
            return False
        db.commit()
        db.refresh(task)
        return True

    if task.status != "QUEUED":
        return False
    task.status, task.started_at, task.progress_pct, task.current_stage = "PROCESSING", now, 15, stage
    db.commit()
    return True


def is_task_active(db: Any, task_id: uuid.UUID) -> bool:
    if hasattr(db, "execute"):
        status_val = db.execute(select(AuditTask.status).where(AuditTask.id == task_id)).scalar_one_or_none()
        return status_val == "PROCESSING"
    row = db.query(AuditTask).filter(AuditTask.id == task_id).first()
    return bool(row and row.status == "PROCESSING")


def mark_task_success(db: Any, task: AuditTask) -> bool:
    """Transisi atomik PROCESSING -> SUCCESS; gagal jika tugas sudah dibatalkan."""
    now = datetime.now(UTC)
    if hasattr(db, "execute"):
        stmt = (
            update(AuditTask)
            .where(AuditTask.id == task.id, AuditTask.status == "PROCESSING")
            .values(status="SUCCESS", progress_pct=100, current_stage="COMPLETED", completed_at=now)
        )
        res = db.execute(stmt)
        if getattr(res, "rowcount", 0) == 0:
            db.rollback()
            return False
        db.commit()
        return True

    if task.status != "PROCESSING":
        db.rollback()
        return False
    task.status, task.progress_pct, task.current_stage, task.completed_at = "SUCCESS", 100, "COMPLETED", now
    db.commit()
    return True
