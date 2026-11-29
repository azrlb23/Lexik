from __future__ import annotations

import types
import uuid

import pytest
from fastapi import HTTPException

from app.api.v1 import auth_email_verify


@pytest.mark.asyncio
async def test_resend_verification_returns_503_when_smtp_fails(monkeypatch):
    async def fake_rate_limit(*args, **kwargs):
        return None

    async def fake_send_now(_user):
        return False

    monkeypatch.setattr(auth_email_verify, "enforce_rate_limit", fake_rate_limit)
    monkeypatch.setattr(auth_email_verify, "send_verification_email_now", fake_send_now)

    user = types.SimpleNamespace(id=uuid.uuid4(), email="u@example.com", full_name="User", email_verified=False)
    with pytest.raises(HTTPException) as exc:
        await auth_email_verify.resend_verification(current_user=user)
    assert exc.value.status_code == 503
    assert exc.value.detail["code"] == "EMAIL_001"


@pytest.mark.asyncio
async def test_resend_verification_returns_sent_true_when_smtp_succeeds(monkeypatch):
    async def fake_rate_limit(*args, **kwargs):
        return None

    async def fake_send_now(_user):
        return True

    monkeypatch.setattr(auth_email_verify, "enforce_rate_limit", fake_rate_limit)
    monkeypatch.setattr(auth_email_verify, "send_verification_email_now", fake_send_now)

    user = types.SimpleNamespace(id=uuid.uuid4(), email="u@example.com", full_name="User", email_verified=False)
    res = await auth_email_verify.resend_verification(current_user=user)
    assert res.data == {"sent": True}
