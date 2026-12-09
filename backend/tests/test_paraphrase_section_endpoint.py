"""Pengujian endpoint /chat/paraphrase terkait konteks bagian dan penolakan."""
from __future__ import annotations

from datetime import datetime, timezone
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi.testclient import TestClient

from app.api.deps import get_current_writer
from app.core.database import get_db
from app.engine.section_detector import SectionMap, SectionSpan
from app.engine.section_types import SectionType
from app.main import app
from app.models.audit import AuditSentence, AuditTask
from app.models.document import Document
from app.models.user import User
from app.services.section_profiles import profile_for


class _Result:
    def __init__(self, items=None): self._items = items or []
    def scalar_one_or_none(self): return self._items[0] if self._items else None
    def scalars(self): return self
    def all(self): return list(self._items)


class _FakeDB:
    def __init__(self, exec_fn): self._exec_fn = exec_fn
    async def execute(self, stmt): return self._exec_fn(stmt)
    async def commit(self): pass


def _build_fixture(text: str, target_sub: str):
    now = datetime.now(timezone.utc)
    user = User(id=uuid.uuid4(), full_name="Penulis", email="u@kampus.ac.id", role="PREMIUM", email_verified_at=now)
    doc = Document(
        id=uuid.uuid4(), user_id=user.id, original_filename="naskah.docx",
        stored_filename="naskah.docx", file_size_bytes=512,
        mime_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
    task = AuditTask(id=uuid.uuid4(), document_id=doc.id, user_id=user.id, status="COMPLETED")
    start = text.index(target_sub)
    sent = AuditSentence(
        id=uuid.uuid4(), audit_task_id=task.id, sentence_index=0,
        sentence_text=target_sub, current_text=target_sub,
        start_char=start, end_char=start + len(target_sub),
    )
    return user, doc, task, sent


def _db_for(doc, task, sents):
    def _exec(stmt):
        sql = str(stmt)
        if "FROM audit_tasks" in sql:
            return _Result([task])
        if "FROM documents" in sql:
            return _Result([doc])
        if "FROM audit_sentences" in sql:
            return _Result(sents)
        return _Result([])

    return _FakeDB(_exec)


def _sample_variations():
    return ([
        {"option_id": 1, "style": "Formal", "text": "Variasi satu.", "predicted_score": 12.0},
        {"option_id": 2, "style": "Ringkas", "text": "Variasi dua.", "predicted_score": 10.0},
        {"option_id": 3, "style": "Analitis", "text": "Variasi tiga.", "predicted_score": 11.0},
    ], "Gemini (test)")


def test_refused_sections_return_422_without_quota_or_charge() -> None:
    cases = [
        (SectionType.DAFTAR_PUSTAKA, "SENTENCE", "DAFTAR PUSTAKA\nSari, 2024. Metodologi Riset.", "Sari, 2024. Metodologi Riset."),
        (SectionType.TABEL_ISI, "SENTENCE", "Tabel 1 Data\nBaris satu nilai 42", "Baris satu nilai 42"),
        (SectionType.DAFTAR_PUSTAKA, "PARAGRAPH", "DAFTAR PUSTAKA\nSari, 2024. Metodologi Riset.", "Sari, 2024. Metodologi Riset."),
    ]
    for sec_type, mode, text, target in cases:
        user, doc, task, sent = _build_fixture(text, target)
        smap = SectionMap(
            sections=[SectionSpan(0, len(text), sec_type, 0.95)] if sec_type == SectionType.DAFTAR_PUSTAKA else [SectionSpan(0, len(text), SectionType.HASIL_PEMBAHASAN, 0.9)],
            blocks=[SectionSpan(text.index(target), len(text), SectionType.TABEL_ISI, 0.95)] if sec_type == SectionType.TABEL_ISI else [],
        )
        app.dependency_overrides[get_current_writer] = lambda u=user: u
        app.dependency_overrides[get_db] = lambda d=_db_for(doc, task, [sent]): d
        try:
            with patch("app.api.v1.chat_paraphrase.get_owned_sentence", new=AsyncMock(return_value=sent)), \
                 patch("app.services.paraphrase_section_loader.get_or_extract_document_text", return_value=text), \
                 patch("app.services.paraphrase_section_loader.get_or_build_section_map", return_value=smap), \
                 patch("app.api.v1.chat_paraphrase.AssistantService.check_ai_quota_available") as mock_quota, \
                 patch("app.api.v1.chat_paraphrase.charge_ai_usage", new=AsyncMock()) as mock_charge:
                resp = TestClient(app).post("/api/v1/chat/paraphrase", json={"sentence_id": str(sent.id), "mode": mode})
                assert resp.status_code == 422
                assert resp.json()["detail"] == profile_for(sec_type).refuse_message
                mock_quota.assert_not_called()
                mock_charge.assert_not_called()
        finally:
            app.dependency_overrides.clear()


def test_abstrak_context_forwarded_and_empty_map_falls_back_to_none() -> None:
    text = "ABSTRAK\nPenelitian ini mengkaji literasi digital. Metode survei digunakan secara acak. Hasil menunjukkan tren positif."
    target = "Metode survei digunakan secara acak."
    user, doc, task, sent = _build_fixture(text, target)
    smap = SectionMap(sections=[SectionSpan(0, len(text), SectionType.ABSTRAK, 0.92)], blocks=[])

    for label, current_smap, expect_ctx in (("abstrak", smap, True), ("empty", SectionMap([], []), False)):
        app.dependency_overrides[get_current_writer] = lambda: user
        app.dependency_overrides[get_db] = lambda: _db_for(doc, task, [sent])
        gen_mock = MagicMock(return_value=_sample_variations())
        try:
            with patch("app.api.v1.chat_paraphrase.get_owned_sentence", new=AsyncMock(return_value=sent)), \
                 patch("app.api.v1.chat_paraphrase.read_wallet", new=AsyncMock(return_value=None)), \
                 patch("app.api.v1.chat_paraphrase.load_scope_sources", new=AsyncMock(return_value=[])), \
                 patch("app.services.paraphrase_section_loader.get_or_extract_document_text", return_value=text), \
                 patch("app.services.paraphrase_section_loader.get_or_build_section_map", return_value=current_smap), \
                 patch("app.api.v1.chat_paraphrase.AssistantService.check_ai_quota_available"), \
                 patch("app.api.v1.chat_paraphrase.AssistantService.generate_paraphrase_variations", gen_mock), \
                 patch("app.api.v1.chat_paraphrase.charge_ai_usage", new=AsyncMock()):
                resp = TestClient(app).post("/api/v1/chat/paraphrase", json={"sentence_id": str(sent.id), "mode": "SENTENCE"})
                assert resp.status_code == 200, label
                ctx = gen_mock.call_args.kwargs.get("context")
                if expect_ctx:
                    assert ctx is not None and ctx.section == SectionType.ABSTRAK
                    assert "literasi digital" in ctx.before and "tren positif" in ctx.after
                else:
                    assert ctx is None
        finally:
            app.dependency_overrides.clear()
