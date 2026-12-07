from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException

from app.api.v1.chat_common import lock_wallet
from app.llm.deepseek_client import DeepSeekRouterClient
from app.llm.gemini_client import GeminiFlashClient
from app.llm.ollama_client import OllamaLocalClient
from app.services import ai_quota
from app.services.upload_charging import debit_wallet


def _wallet(trial=3, balance=0, allowance=0):
    return SimpleNamespace(ai_trial_remaining=trial, balance=balance, ai_chat_allowance_remaining=allowance)


def _db_with(wallet):
    result = MagicMock()
    result.scalar_one_or_none.return_value = wallet
    db = MagicMock()
    db.execute = AsyncMock(return_value=result)
    return db


@pytest.mark.parametrize("fn", [debit_wallet, lock_wallet])
def test_wallet_select_locks_and_refreshes_row(fn):
    """UPL-020: SELECT FOR UPDATE harus menimpa objek wallet basi di identity map."""
    wallet = SimpleNamespace(balance=5)
    db = _db_with(wallet)
    if fn is debit_wallet:
        asyncio.run(fn(db, "u1", 1))
    else:
        asyncio.run(fn(db, "u1"))
    stmt = db.execute.await_args.args[0]
    assert stmt._for_update_arg is not None
    assert stmt.get_execution_options().get("populate_existing") is True


def test_debit_wallet_insufficient_balance_402():
    with pytest.raises(HTTPException) as exc:
        asyncio.run(debit_wallet(_db_with(SimpleNamespace(balance=1)), "u1", 2))
    assert exc.value.status_code == 402


@pytest.mark.parametrize("mode", ["SENTENCE", "PARAGRAPH"])
def test_free_user_can_use_paraphrase_trial(mode):
    """PAR-005: FREE dengan trial > 0 tidak boleh kena 403 PREMIUM_REQUIRED."""
    user, wallet = SimpleNamespace(role="FREE"), _wallet(trial=3)
    ai_quota.check_available(user, wallet, mode=mode)
    assert ai_quota.consume(user, wallet, mode=mode)[0] == 2


def test_free_user_trial_exhausted_returns_402():
    user = SimpleNamespace(role="FREE")
    with pytest.raises(HTTPException) as exc:
        ai_quota.check_available(user, _wallet(trial=0), mode="SENTENCE")
    assert exc.value.status_code == 402
    with pytest.raises(HTTPException) as exc:
        ai_quota.consume(user, _wallet(trial=0), mode="PARAGRAPH")
    assert exc.value.status_code == 402


@pytest.mark.parametrize("role", ["FREE", "PREMIUM"])
def test_full_page_rejected_with_422_for_any_user(role):
    with pytest.raises(HTTPException) as exc_chk:
        ai_quota.check_available(SimpleNamespace(role=role), _wallet(trial=3, balance=5), mode="FULL_PAGE")
    assert exc_chk.value.status_code == 422
    with pytest.raises(HTTPException) as exc_con:
        ai_quota.consume(SimpleNamespace(role=role), _wallet(trial=3, balance=5), mode="FULL_PAGE")
    assert exc_con.value.status_code == 422


@pytest.mark.parametrize("body", [
    {"choices": [{"message": {"content": None}}]},
    {"choices": [{"message": {}}]},
    {"choices": [{"message": None}]},
    {"choices": [{"message": {"content": "   "}}]},
])
def test_deepseek_null_content_returns_none(body):
    """PAR-008: content None tidak boleh memicu AttributeError (HTTP 500)."""
    client = DeepSeekRouterClient(api_key="k", model="m")
    resp = MagicMock(status_code=200)
    resp.json.return_value = body
    with patch("httpx.Client.post", return_value=resp):
        assert client.generate_text("p") is None
        assert client.generate_json("p") is None


def test_ollama_and_gemini_null_content_return_none():
    resp = MagicMock(status_code=200)
    resp.json.return_value = {"choices": [{"message": {"content": None}}]}
    with patch("httpx.Client.post", return_value=resp):
        assert OllamaLocalClient().generate_text("p") is None
    resp.json.return_value = {"candidates": [{"content": {"parts": [{"text": None}]}}]}
    with patch("httpx.Client.post", return_value=resp):
        assert GeminiFlashClient(api_key="k", model="m").generate_text("p") is None
