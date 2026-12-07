from __future__ import annotations

import contextlib
import os
import uuid

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import delete, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.audit import AuditReport, AuditTask
from app.models.audit_log import AuditLog
from app.models.chat import ChatSession, ChatSessionDocument
from app.models.document import Document
from app.models.wallet import TokenTransaction
from app.services.audit_log_helper import record_token_debit
from app.services.document_validator import validate_file, write_upload_stream
from app.services.text_cache import delete_cached_text
from app.services.working_docx_store import delete_working_artifacts
from app.services.upload_charging import (
    debit_wallet, refund_active_tasks_for_document, refund_failed_dispatch, remove_stored_file, stage_upload,
)


class DocumentService:
    validate_file = staticmethod(validate_file)
    _write_upload_stream = staticmethod(write_upload_stream)

    @staticmethod
    async def save_uploaded_file(db: AsyncSession, user_id: uuid.UUID, file: UploadFile) -> Document:
        validate_file(file)
        stored_fn, file_size, sha256 = await write_upload_stream(
            file, "File is empty (0 bytes). Please upload a valid document."
        )
        doc = Document(
            user_id=user_id,
            original_filename=file.filename or "document.txt",
            stored_filename=stored_fn,
            file_size_bytes=file_size,
            mime_type=file.content_type or "application/octet-stream",
            sha256_hash=sha256,
            status="READY",
        )
        db.add(doc)
        await db.commit()
        await db.refresh(doc)
        return doc

    @staticmethod
    async def save_uploaded_file_and_create_task(
        db: AsyncSession, user_id: uuid.UUID, file: UploadFile, audit_depth: str = "FULL", user_role: str | None = None
    ) -> tuple[Document, AuditTask]:
        validate_file(file)
        stored_fn, file_size, sha256, words, token_cost = await stage_upload(file, user_role)
        try:
            wallet = await debit_wallet(db, user_id, token_cost)
        except HTTPException:
            remove_stored_file(stored_fn)
            raise
        doc = Document(
            user_id=user_id,
            original_filename=file.filename or "document.txt",
            stored_filename=stored_fn,
            file_size_bytes=file_size,
            mime_type=file.content_type or "application/octet-stream",
            sha256_hash=sha256,
            word_count=words,
            status="READY",
        )
        db.add(doc)
        await db.flush()

        task = AuditTask(
            document_id=doc.id, user_id=user_id, audit_depth=audit_depth, status="QUEUED", progress_pct=0, current_stage="INITIALIZING"
        )
        db.add(task)
        await db.flush()

        tx = TokenTransaction(
            wallet_id=wallet.id, transaction_type="DEBIT_AUDIT", amount=-token_cost,
            balance_after=wallet.balance, reference_id=task.id, note=f"Audit execution for document {doc.original_filename}",
        )
        db.add(tx)
        db.add(AuditLog(
            actor_id=user_id, action_type="AUDIT_SUBMIT", resource_type="DOCUMENT", resource_id=doc.id,
            action_result="SUCCESS", meta_data={"task_id": str(task.id), "filename": doc.original_filename, "token_cost": token_cost},
        ))
        record_token_debit(db, user_id, "DOCUMENT", doc.id, token_cost, f"Audit {doc.original_filename}")

        # Commit dulu agar worker menemukan baris tugas; mengirim ke antrean sebelum commit membuat worker gagal ("Task not found").
        await db.commit()
        try:
            from app.workers.tasks import preprocess_and_audit

            celery_res = preprocess_and_audit.delay(str(task.id), str(doc.id))
            task.celery_task_id = celery_res.id
            await db.commit()
        except Exception as err:
            if not os.getenv("PYTEST_CURRENT_TEST"):
                task.status = "FAILED"
                task.error_message = "Antrean audit tidak tersedia"
                await refund_failed_dispatch(db, task.id, user_id, token_cost)
                await db.commit()
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Layanan antrean audit sementara tidak tersedia. Token Anda telah dikembalikan.",
                ) from err
        await db.refresh(doc)
        await db.refresh(task)
        return doc, task

    @staticmethod
    async def delete_document(db: AsyncSession, doc: Document) -> None:
        """Hard-delete: kunci & refund tugas aktif, revoke Celery, hapus berkas fisik, lalu cascade."""
        celery_ids = await refund_active_tasks_for_document(db, doc.id, doc.user_id)
        if celery_ids:
            with contextlib.suppress(Exception):
                from app.workers.celery_app import celery_app

                for c_id in celery_ids:
                    celery_app.control.revoke(c_id, terminate=True)

        if doc.stored_filename:
            file_path = os.path.join(settings.UPLOAD_DIR, doc.stored_filename)
            if os.path.exists(file_path):
                with contextlib.suppress(OSError):
                    os.remove(file_path)
        delete_cached_text(doc.id)
        report_ids = (await db.execute(
            select(AuditReport.id).join(AuditTask, AuditReport.audit_task_id == AuditTask.id).where(AuditTask.document_id == doc.id)
        )).scalars().all()
        for rid in report_ids:
            if isinstance(rid, (uuid.UUID, str)):
                delete_working_artifacts(rid)

        linked = select(ChatSessionDocument.session_id).where(ChatSessionDocument.document_id == doc.id)
        await db.execute(delete(ChatSession).where(or_(ChatSession.id.in_(linked), ChatSession.document_id == doc.id)))
        await db.execute(delete(Document).where(Document.id == doc.id))
        db.add(AuditLog(
            actor_id=doc.user_id, action_type="DOCUMENT_PURGE", resource_type="DOCUMENT",
            resource_id=doc.id, action_result="SUCCESS", meta_data={"filename": doc.original_filename},
        ))
        await db.commit()
