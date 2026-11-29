from __future__ import annotations

import logging
import types
import uuid
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from app.core.config import settings
from app.models.audit import AuditTask
from app.models.wallet import TokenTransaction, TokenWallet
from app.services.billing_service import BillingService
from app.services.upload_charging import refund_active_tasks_for_document
from app.workers.audit_refunds import handle_web_scan_refund
from app.workers.task_state import is_task_active, mark_task_processing, mark_task_success


def test_mark_task_processing_skips_non_queued():
    task = AuditTask(id=uuid.uuid4(), status="CANCELLED")
    db = types.SimpleNamespace(commit=lambda: None, rollback=lambda: None)
    assert mark_task_processing(db, task) is False


def test_mark_task_success_rejects_cancelled_task():
    task = AuditTask(id=uuid.uuid4(), status="CANCELLED")
    rolled_back = {"called": False}
    db = types.SimpleNamespace(
        commit=lambda: None,
        rollback=lambda: rolled_back.__setitem__("called", True),
    )
    assert mark_task_success(db, task) is False
    assert rolled_back["called"] is True


def test_web_scan_refund_skips_when_no_debit_found():
    user_id = uuid.uuid4()
    task = AuditTask(id=uuid.uuid4(), user_id=user_id, audit_depth="FULL")
    wallet = TokenWallet(id=uuid.uuid4(), user_id=user_id, balance=5)
    added = []

    class FakeQuery:
        def __init__(self, model):
            self.model = model

        def filter(self, *args, **kwargs):
            return self

        def with_for_update(self):
            return self

        def first(self):
            if self.model is TokenWallet:
                return wallet
            return None

    db = types.SimpleNamespace(query=lambda m: FakeQuery(m), add=added.append)
    result = types.SimpleNamespace(web_scan_available=False, web_scan_note="timeout")
    handle_web_scan_refund(db, task, result, logging.getLogger("test"))
    assert wallet.balance == 5
    assert added == []


@pytest.mark.asyncio
async def test_billing_create_invoice_raises_502_in_production_when_midtrans_fails(monkeypatch):
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")

    async def fake_snap(*args, **kwargs):
        return None

    monkeypatch.setattr("app.services.billing_service.create_snap_token", fake_snap)
    db = types.SimpleNamespace(add=lambda *_: None, commit=AsyncMock(), refresh=AsyncMock())
    with pytest.raises(HTTPException) as exc:
        await BillingService.create_topup_invoice(db, uuid.uuid4(), "pkg_starter")
    assert exc.value.status_code == 502
    assert exc.value.detail["code"] == "BILLING_002"
    assert TokenTransaction.__tablename__ == "token_transactions"


def test_sql_update_path_for_task_state():
    task = AuditTask(id=uuid.uuid4(), status="QUEUED")
    db_zero = types.SimpleNamespace(
        execute=lambda *_: types.SimpleNamespace(rowcount=0),
        rollback=lambda: None,
        commit=lambda: None,
        refresh=lambda *_: None,
    )
    assert mark_task_processing(db_zero, task) is False
    assert mark_task_success(db_zero, task) is False

    db_one = types.SimpleNamespace(
        execute=lambda *_: types.SimpleNamespace(rowcount=1),
        rollback=lambda: None,
        commit=lambda: None,
        refresh=lambda *_: None,
    )
    assert mark_task_processing(db_one, task) is True
    assert mark_task_success(db_one, task) is True


def test_is_task_active_reads_fresh_scalar_status():
    db_cancelled = types.SimpleNamespace(
        execute=lambda *_: types.SimpleNamespace(scalar_one_or_none=lambda: "CANCELLED")
    )
    db_processing = types.SimpleNamespace(
        execute=lambda *_: types.SimpleNamespace(scalar_one_or_none=lambda: "PROCESSING")
    )
    assert is_task_active(db_cancelled, uuid.uuid4()) is False
    assert is_task_active(db_processing, uuid.uuid4()) is True


@pytest.mark.asyncio
async def test_refund_active_tasks_for_document_cancels_and_refunds():
    doc_id, user_id, task_id = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    task = AuditTask(id=task_id, user_id=user_id, document_id=doc_id, status="PROCESSING", celery_task_id="cel-123")
    debit = TokenTransaction(id=uuid.uuid4(), transaction_type="DEBIT_AUDIT", amount=-2, reference_id=task_id)
    wallet = TokenWallet(id=uuid.uuid4(), user_id=user_id, balance=3)

    responses = [
        types.SimpleNamespace(scalars=lambda: types.SimpleNamespace(all=lambda: [task])),
        types.SimpleNamespace(scalar_one_or_none=lambda: debit),
        types.SimpleNamespace(scalar_one_or_none=lambda: wallet),
        types.SimpleNamespace(scalar_one_or_none=lambda: None),
    ]
    added = []
    db = types.SimpleNamespace(execute=AsyncMock(side_effect=responses), add=added.append)
    celery_ids = await refund_active_tasks_for_document(db, doc_id, user_id)
    assert celery_ids == ["cel-123"]
    assert task.status == "CANCELLED"
    assert task.completed_at is not None
    assert wallet.balance == 5
    assert len(added) == 1
    assert added[0].transaction_type == "CREDIT_REFUND"
