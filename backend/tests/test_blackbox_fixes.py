from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.api.v1 import audits as audits_router
from app.api.v1 import auth_helpers, billing as billing_router
from app.core.security import get_password_hash
from app.llm.deepseek_client import DeepSeekRouterClient
from app.models.audit import AuditTask
from app.models.wallet import TokenWallet
from app.schemas.auth import ChangePasswordRequest, VerifyEmailRequest
from app.services import ai_quota, auth_security, email_verification as ev, login_lockout
from app.services.paraphrase_prompt import score_paraphrase_variations
from app.services.upload_charging import debit_wallet


class _SyncAsAsyncDB:
    def __init__(self, session: Session) -> None:
        self._s = session

    def add(self, obj) -> None:
        self._s.add(obj)

    async def execute(self, stmt):
        return self._s.execute(stmt)

    async def flush(self) -> None:
        self._s.flush()


@pytest.mark.asyncio
async def test_upl020_debit_wallet_atomic_update_and_rejects_insufficient():
    engine = create_engine("sqlite:///:memory:")
    TokenWallet.__table__.create(engine)
    uid = uuid.uuid4()
    with Session(engine) as s:
        s.add(TokenWallet(user_id=uid, balance=3))
        s.commit()
        db = _SyncAsAsyncDB(s)
        w = await debit_wallet(db, uid, 2)
        assert w.balance == 1
        with pytest.raises(HTTPException) as exc:
            await debit_wallet(db, uid, 2)
        assert exc.value.status_code == 402
        assert "1" in exc.value.detail


@pytest.mark.asyncio
async def test_auth020_verify_email_locks_after_5_wrong_otps_including_short():
    req = VerifyEmailRequest(code="789")
    assert req.code == "789"
    email = f"otp-{uuid.uuid4().hex[:8]}@example.com"
    auth_security._LOCAL_OTP_FAILS.pop(f"otp_fail:verify:{email}", None)
    user = SimpleNamespace(id=uuid.uuid4(), email=email, email_verified_at=None)
    db = MagicMock()
    db.commit = AsyncMock()
    for bad in ["789", "abc", "000000", "12", "999999"]:
        with pytest.raises(HTTPException) as exc:
            await ev.verify_user_email(db, user, VerifyEmailRequest(code=bad).code)
        assert exc.value.status_code == 400
    with pytest.raises(HTTPException) as locked:
        await ev.verify_user_email(db, user, ev.current_code(user))
    assert locked.value.status_code == 429


@pytest.mark.asyncio
async def test_acc007_change_password_rejects_same_password():
    pw = "StrongPass#2026"
    user = SimpleNamespace(id=uuid.uuid4(), password_hash=get_password_hash(pw))
    db = MagicMock(execute=AsyncMock(), commit=AsyncMock())
    with pytest.raises(HTTPException) as exc:
        await auth_helpers.change_password(ChangePasswordRequest(old_password=pw, new_password=pw), current_user=user, db=db)
    assert exc.value.status_code == 400
    assert "sama" in exc.value.detail.lower()


@pytest.mark.asyncio
async def test_bil014_get_invoice_pdf_rejects_pending_with_403():
    uid = uuid.uuid4()
    inv = SimpleNamespace(id=uuid.uuid4(), user_id=uid, order_id="VT-PEND-1", status="PENDING")
    res = MagicMock()
    res.scalar_one_or_none.return_value = inv
    db = MagicMock(execute=AsyncMock(return_value=res))
    with pytest.raises(HTTPException) as exc:
        await billing_router.get_invoice_pdf(str(inv.id), current_user=SimpleNamespace(id=uid, role="FREE"), db=db)
    assert exc.value.status_code == 403 and "INVOICE_NOT_PAID" in exc.value.detail


@pytest.mark.asyncio
async def test_his004_export_csv_includes_filename_score_and_sanitizes():
    uid = uuid.uuid4()
    task = AuditTask(
        id=uuid.uuid4(), user_id=uid, document_id=uuid.uuid4(), audit_depth="FULL",
        status="COMPLETED", progress_pct=100, started_at=datetime(2026, 1, 1, tzinfo=timezone.utc), completed_at=None,
    )
    res = MagicMock()
    res.all.return_value = [(task, "=cmd|'calc'!A0", Decimal("42.50"))]
    db = MagicMock(execute=AsyncMock(return_value=res))
    resp = await audits_router.export_audit_history_csv(current_user=SimpleNamespace(id=uid), db=db)
    csv_text = resp.body.decode("utf-8")
    assert "Nama Berkas,Kedalaman,Status,Skor Komposit (%)" in csv_text
    assert "'=cmd|'calc'!A0" in csv_text and "42.5" in csv_text


@pytest.mark.parametrize("mode", ["SENTENCE", "PARAGRAPH"])
def test_par005_free_user_with_trial_allowed(mode):
    ai_quota.check_available(SimpleNamespace(role="FREE"), SimpleNamespace(ai_trial_remaining=2, balance=0, ai_chat_allowance_remaining=0), mode=mode)


def test_par008_deepseek_generate_text_handles_none_content():
    mock_resp = MagicMock(status_code=200)
    mock_resp.json.return_value = {"choices": [{"message": {"content": None}}]}
    with patch("app.llm.deepseek_client.httpx.Client") as cli:
        cli.return_value.__enter__.return_value.post.return_value = mock_resp
        assert DeepSeekRouterClient(api_key="test-key", model="m").generate_text("hello") is None


@pytest.mark.asyncio
async def test_auth031_login_lockout_after_5_failures():
    assert login_lockout.MAX_LOGIN_FAILURES == 5
    email = f"lock-{uuid.uuid4().hex[:8]}@example.com"
    with patch("app.services.login_lockout._redis_call", AsyncMock(return_value=None)):
        for _ in range(5):
            await login_lockout.record_login_failure(email)
        with pytest.raises(HTTPException) as exc:
            await login_lockout.check_login_lock(email)
        assert exc.value.status_code == 429 and "15 menit" in exc.value.detail and "5 kali" in exc.value.detail


def test_par002_score_paraphrase_variations_sorts_safe_first():
    orig = "Penelitian ini menganalisis dampak perubahan iklim terhadap ketahanan pangan nasional."
    src = "Kajian akademis mengenai kebijakan energi terbarukan di kawasan Asia Tenggara."
    vars_in = [{"option_id": 1, "text": src}, {"option_id": 2, "text": orig}, {"option_id": 3, "text": "Produktivitas pertanian domestik menghadapi ancaman serius akibat pergeseran pola cuaca global."}]
    out = score_paraphrase_variations(orig, vars_in, [src])
    assert [v["option_id"] for v in out] == [3, 2, 1]
    assert out[0]["too_similar_to_original"] is False and out[1]["too_similar_to_original"] is True
