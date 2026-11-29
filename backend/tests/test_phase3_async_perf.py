from __future__ import annotations

import os
import stat
import time
import types
import uuid
from unittest.mock import AsyncMock

import pytest

from app.core.database import async_engine
from app.core.rate_limiter import match_rate_rule
from app.engine.bibliography_parser import BibliographyEntry
from app.engine.citation_verifier import CitationVerifier
from app.llm.gemini_client import GeminiFlashClient
from app.models.chat import ChatMessage
from app.services.text_cache import delete_cached_text, read_cached_text, write_cached_text


def test_rate_limiter_covers_estimate_and_check_similarity():
    assert match_rate_rule("/api/v1/documents/estimate", "POST") == ("/api/v1/documents/estimate", 30, 60)
    assert match_rate_rule("/api/v1/chat/check-similarity", "POST") == ("/api/v1/chat/check-similarity", 30, 60)


def test_async_engine_pool_configured():
    pool = async_engine.pool
    assert pool.size() == 10
    assert pool._max_overflow == 20


def test_text_cache_write_read_delete(tmp_path, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))
    doc_id = uuid.uuid4()
    write_cached_text(doc_id, "Isi naskah akademik uji coba.")
    assert read_cached_text(doc_id) == "Isi naskah akademik uji coba."
    mode = stat.S_IMODE(os.stat(tmp_path / f"{doc_id}.txt").st_mode)
    assert mode == 0o600
    delete_cached_text(doc_id)
    assert read_cached_text(doc_id) is None


def test_chat_message_has_seq_column():
    assert hasattr(ChatMessage, "seq")


def test_gemini_client_caps_models_at_3_and_respects_budget():
    client = GeminiFlashClient(api_key="test-key", model="gemini-3.8-flash")
    assert len(client._candidate_models()) == 3
    expired_deadline = time.monotonic() - 1.0
    assert client._post_model("gemini-3.8-flash", {}, deadline=expired_deadline) is None


def test_citation_verifier_does_not_block_on_slow_futures(monkeypatch):
    verifier = CitationVerifier(timeout_s=0.2, overall_timeout_s=0.3)

    def slow_verify(_entry):
        time.sleep(2.0)
        return types.SimpleNamespace(start_char=0, status="UNVERIFIED")

    monkeypatch.setattr(verifier, "_verify_one", slow_verify)
    entries = [BibliographyEntry(raw_text="Smith (2020).", start_char=0, end_char=13, doi=None, year="2020", title_query="Test")]
    t0 = time.monotonic()
    res = verifier.verify_entries(entries)
    elapsed = time.monotonic() - t0
    assert res == []
    assert elapsed < 1.0
    assert AsyncMock is not None
