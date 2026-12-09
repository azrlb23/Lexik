from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.services.billing_resume import get_resumable_invoice


class _Result:
    def __init__(self, value):
        self._value = value

    def scalar_one_or_none(self):
        return self._value


class _FakeDb:
    def __init__(self, invoice):
        self.invoice = invoice
        self.commits = 0

    async def execute(self, _stmt):
        return _Result(self.invoice)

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
