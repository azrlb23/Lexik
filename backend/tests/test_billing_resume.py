from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.services.billing_resume import (
    cancel_pending_invoice,
    expire_overdue_pending_invoices,
    get_resumable_invoice,
)


class _Result:
    def __init__(self, value, rowcount=0):
        self._value = value
        self.rowcount = rowcount

    def scalar_one_or_none(self):
        return self._value


class _FakeDb:
    def __init__(self, invoice, rowcount=0):
        self.invoice = invoice
        self.rowcount = rowcount
        self.commits = 0

    async def execute(self, _stmt):
        return _Result(self.invoice, rowcount=self.rowcount)

    async def commit(self):
        self.commits += 1


def _invoice(status="PENDING", hours=2, token="tok-123"):
    return SimpleNamespace(
        order_id="VT-1",
        status=status,
        snap_token=token,
        expires_at=datetime.now(timezone.utc) + timedelta(hours=hours),
    )


def _run(db):
    return asyncio.run(get_resumable_invoice(db, uuid.uuid4(), "VT-1"))


def test_pending_invoice_can_be_resumed():
    inv = _invoice()
    assert _run(_FakeDb(inv)) is inv


def test_missing_invoice_returns_404():
    with pytest.raises(HTTPException) as exc:
        _run(_FakeDb(None))
    assert exc.value.status_code == 404


@pytest.mark.parametrize("status", ["PAID", "EXPIRED", "FAILED", "CANCEL"])
def test_non_pending_invoice_is_rejected(status):
    with pytest.raises(HTTPException) as exc:
        _run(_FakeDb(_invoice(status=status)))
    assert exc.value.status_code == 409


def test_overdue_invoice_is_marked_expired():
    inv = _invoice(hours=-1)
    db = _FakeDb(inv)
    with pytest.raises(HTTPException) as exc:
        _run(db)
    assert exc.value.status_code == 409
    assert inv.status == "EXPIRED" and db.commits == 1


def test_invoice_without_snap_token_is_rejected():
    with pytest.raises(HTTPException) as exc:
        _run(_FakeDb(_invoice(token=None)))
    assert exc.value.status_code == 409


def test_expire_overdue_pending_invoices_marks_failed():
    db_hit = _FakeDb(None, rowcount=2)
    assert asyncio.run(expire_overdue_pending_invoices(db_hit, user_id=uuid.uuid4())) == 2
    assert db_hit.commits == 1

    db_miss = _FakeDb(None, rowcount=0)
    assert asyncio.run(expire_overdue_pending_invoices(db_miss)) == 0
    assert db_miss.commits == 0


def test_cancel_pending_invoice_success_and_logs_reason(caplog):
    inv = _invoice()
    db = _FakeDb(inv)
    with caplog.at_level("INFO"):
        res = asyncio.run(cancel_pending_invoice(db, uuid.uuid4(), "VT-1", "salah pilih paket"))
    assert res is inv and inv.status == "CANCEL" and db.commits == 1
    assert "salah pilih paket" in caplog.text


def test_cancel_pending_invoice_missing_returns_404():
    with pytest.raises(HTTPException) as exc:
        asyncio.run(cancel_pending_invoice(_FakeDb(None), uuid.uuid4(), "VT-404", "batal"))
    assert exc.value.status_code == 404


@pytest.mark.parametrize("status", ["PAID", "EXPIRED", "FAILED", "CANCEL"])
def test_cancel_non_pending_invoice_returns_409(status):
    with pytest.raises(HTTPException) as exc:
        asyncio.run(cancel_pending_invoice(_FakeDb(_invoice(status=status)), uuid.uuid4(), "VT-1", "batal"))
    assert exc.value.status_code == 409


def test_cancel_overdue_invoice_marks_failed_and_returns_409():
    inv = _invoice(hours=-1)
    db = _FakeDb(inv)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(cancel_pending_invoice(db, uuid.uuid4(), "VT-1", "batal"))
    assert exc.value.status_code == 409
    assert inv.status == "FAILED" and db.commits == 1
