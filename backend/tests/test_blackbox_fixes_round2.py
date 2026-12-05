from __future__ import annotations

import uuid
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models.audit import AuditReport, AuditTask
from app.models.audit_log import AuditLog
from app.models.document import Document
from app.models.invoice import Invoice
from app.models.user import User
from app.models.wallet import TokenTransaction, TokenWallet
from app.services.admin_monitoring_service import get_analytics, list_audit_logs_data
from app.services.admin_trends_service import get_overview_extras
from app.services.admin_users_service import list_users
from app.services.token_pricing import ensure_minimum_words
from app.services.upload_charging import stage_upload


class _SyncAsAsyncDB:
    def __init__(self, session: Session) -> None:
        self._s = session

    async def execute(self, stmt):
        return self._s.execute(stmt)


def test_upl007_scanned_pdf_zero_words_raises_422():
    with pytest.raises(HTTPException) as exc:
        ensure_minimum_words(0, is_pdf=True)
    assert exc.value.status_code == 422
    assert "lapisan teks" in exc.value.detail
    assert "hasil pindai" in exc.value.detail


def test_upl007_short_non_pdf_raises_422_minimal():
    with pytest.raises(HTTPException) as exc:
        ensure_minimum_words(10, is_pdf=False)
    assert exc.value.status_code == 422
    assert "Minimal" in exc.value.detail


@pytest.mark.asyncio
async def test_upl007_stage_upload_passes_is_pdf_flag(tmp_path):
    upload = SimpleNamespace(filename="scan.pdf", content_type="application/pdf")
    with (
        patch("app.services.upload_charging.write_upload_stream", AsyncMock(return_value=("scan.pdf", 128, "abc"))),
        patch("app.services.upload_charging.verify_content", return_value=None),
        patch("app.services.upload_charging.count_strict_words_in_file", return_value=0),
        patch("app.services.upload_charging.remove_stored_file") as rm,
    ):
        with pytest.raises(HTTPException) as exc:
            await stage_upload(upload, "FREE")
    assert exc.value.status_code == 422
    assert "lapisan teks" in exc.value.detail
    rm.assert_called_once_with("scan.pdf")


@pytest.mark.asyncio
async def test_adm005_list_audit_logs_filters_failure_and_blocked():
    engine = create_engine("sqlite:///:memory:")
    AuditLog.__table__.create(engine)
    with Session(engine) as s:
        s.add_all([
            AuditLog(id=uuid.uuid4(), action_type="LOGIN", action_result="SUCCESS", meta_data={}),
            AuditLog(id=uuid.uuid4(), action_type="LOGIN", action_result="FAILURE", meta_data={}),
            AuditLog(id=uuid.uuid4(), action_type="LOGIN", action_result="BLOCKED", meta_data={}),
        ])
        s.commit()
        db = _SyncAsAsyncDB(s)

        failure_res = await list_audit_logs_data(db, result="FAILURE")
        assert failure_res.total == 2
        assert {item.action_result for item in failure_res.items} == {"FAILURE", "BLOCKED"}

        blocked_res = await list_audit_logs_data(db, result="BLOCKED")
        assert blocked_res.total == 1
        assert [item.action_result for item in blocked_res.items] == ["BLOCKED"]

        success_res = await list_audit_logs_data(db, result="success")
        assert success_res.total == 1
        assert [item.action_result for item in success_res.items] == ["SUCCESS"]


@pytest.mark.asyncio
async def test_adm_excludes_unverified_users_from_listing_and_analytics():
    engine = create_engine("sqlite:///:memory:")
    tables = (
        User.__table__,
        TokenWallet.__table__,
        TokenTransaction.__table__,
        Document.__table__,
        AuditTask.__table__,
        AuditReport.__table__,
        Invoice.__table__,
    )
    for tbl in tables:
        tbl.create(engine)

    now = datetime.now(timezone.utc)
    with Session(engine) as s:
        s.add_all([
            User(
                id=uuid.uuid4(),
                full_name="Verified User",
                email="verified@example.com",
                password_hash="x",
                role="FREE",
                is_active=True,
                email_verified_at=now,
            ),
            User(
                id=uuid.uuid4(),
                full_name="Verified Premium",
                email="premium@example.com",
                password_hash="x",
                role="PREMIUM",
                is_active=False,
                email_verified_at=now,
            ),
            User(
                id=uuid.uuid4(),
                full_name="Unverified Ghost",
                email="ghost@example.com",
                password_hash="x",
                role="FREE",
                is_active=True,
                email_verified_at=None,
            ),
        ])
        s.commit()
        db = _SyncAsAsyncDB(s)

        listed = await list_users(db)
        assert listed.total == 2
        assert {item.email for item in listed.items} == {"verified@example.com", "premium@example.com"}

        analytics = await get_analytics(db)
        assert analytics["active_users"] == 1

        extras = await get_overview_extras(db)
        assert extras.new_users_7d == 2
        assert extras.role_distribution["FREE"] == 1
        assert extras.role_distribution["PREMIUM"] == 1
