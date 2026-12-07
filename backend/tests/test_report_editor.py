from __future__ import annotations

from datetime import datetime, timezone
import os
import sys
import uuid
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app.api.deps import get_current_user, get_current_writer
from app.core.database import get_db
from app.main import app
from app.models.audit import AuditReport, AuditSentence, AuditTask
from app.models.user import User
from app.services.html_document_service import load_revised_html
from app.services.paraphrase_recheck import RECHECK_FULL, RecheckResult


class _Result:
    def __init__(self, items=None):
        self._items = items or []

    def scalar_one_or_none(self):
        return self._items[0] if self._items else None

    def scalars(self):
        return self

    def all(self):
        return list(self._items)


class _FakeDB:
    def __init__(self, exec_fn):
        self._exec_fn = exec_fn

    async def execute(self, stmt): return self._exec_fn(stmt)
    async def commit(self): pass


def _make_fixtures():
    now = datetime.now(timezone.utc)
    user = User(id=uuid.uuid4(), full_name="Penulis Uji", email="u@kampus.ac.id", role="PREMIUM", email_verified_at=now)
    task = AuditTask(id=uuid.uuid4(), document_id=uuid.uuid4(), user_id=user.id, status="COMPLETED", user=user, sentences=[])
    report = AuditReport(
        id=uuid.uuid4(), audit_task_id=task.id, verification_uuid=uuid.uuid4(),
        document_text="Kalimat lama yang akan diperbaiki.", heatmap_annotations=[], matched_sources=[],
        score_composite=60.0, generated_at=now, audit_task=task,
    )
    sent = AuditSentence(
        id=uuid.uuid4(), audit_task_id=task.id, sentence_index=0, start_char=0, end_char=34,
        sentence_text="Kalimat lama yang akan diperbaiki.", current_text="Kalimat lama yang akan diperbaiki.",
        similarity_score=85.0, match_type="RED",
    )
    task.sentences = [sent]
    return user, report, sent


def test_put_document_content_blocks_plagiarism_and_saves_with_ai_warning(tmp_path):
    user, report, _ = _make_fixtures()
    app.dependency_overrides[get_current_writer] = lambda: user
    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_db] = lambda: _FakeDB(lambda _s: _Result([report]))
    try:
        client = TestClient(app)
        with (
            patch("app.api.v1.report_editor.rate_limiter.check", new=AsyncMock(return_value=(True, 0))),
            patch("app.services.html_document_service.settings.UPLOAD_DIR", str(tmp_path)),
        ):
            with patch("app.api.v1.report_editor.recheck_replacement", return_value=RecheckResult(False, RECHECK_FULL, "Masih sama")):
                bad = client.put(f"/api/v1/reports/{report.id}/document-content", json={"html": "<p>Teks jiplakan dari jurnal.</p>"})
            assert bad.status_code == 400 and "PARAPHRASE_TOO_SIMILAR" in bad.json()["detail"]

            with patch("app.api.v1.report_editor.recheck_replacement", return_value=RecheckResult(True, RECHECK_FULL)), \
                 patch("app.api.v1.report_editor.detect_sentence_ai_signals", return_value=[("em_dash", 0.8, "Pola em-dash AI")]):
                ok = client.put(f"/api/v1/reports/{report.id}/document-content", json={"html": "<p>Tulisan asli <strong>baru</strong> — rapi.</p><script>x()</script>"})
            assert ok.status_code == 200
            payload = ok.json()["data"]
            assert payload["plagiarism_passed"] is True and payload["ai_warning"] is True
            assert payload["ai_reason"] == "Pola em-dash AI" and "<script>" not in payload["html"]
            assert load_revised_html(report.id) == payload["html"]
            got = client.get(f"/api/v1/reports/{report.id}")
            assert got.status_code == 200 and got.json()["data"]["document_html"] == payload["html"]
    finally:
        app.dependency_overrides.clear()


def test_apply_paraphrase_returns_plagiarism_ai_warning_and_updates_sidecar(tmp_path):
    user, report, sent = _make_fixtures()
    app.dependency_overrides[get_current_writer] = lambda: user
    app.dependency_overrides[get_db] = lambda: _FakeDB(lambda s: _Result([report] if "FROM audit_reports" in str(s) else [sent]))
    try:
        client = TestClient(app)
        with patch("app.api.v1.chat_paraphrase.rate_limiter.check", new=AsyncMock(return_value=(True, 0))), \
             patch("app.api.v1.chat_paraphrase.recheck_replacement", return_value=RecheckResult(True, RECHECK_FULL)), \
             patch("app.services.paraphrase_helper.detect_sentence_ai_signals", return_value=[("em_dash", 0.8, "Em-dash AI")]), \
             patch("app.services.html_document_service.settings.UPLOAD_DIR", str(tmp_path)):
            resp = client.post("/api/v1/chat/apply-paraphrase", json={
                "sentence_id": str(sent.id), "mode": "SENTENCE",
                "selected_text": "Kalimat parafrase mandiri yang rapi — jelas.",
                "selected_html": "<p><strong>Kalimat parafrase</strong> mandiri yang rapi — jelas.</p>",
            })
            assert resp.status_code == 200
            data = resp.json()["data"]
            assert data["plagiarism_passed"] is True and data["ai_warning"] is True and data["ai_reason"] == "Em-dash AI"
            assert load_revised_html(report.id) == "<p><strong>Kalimat parafrase</strong> mandiri yang rapi — jelas.</p>"
    finally:
        app.dependency_overrides.clear()


def test_put_document_content_checks_changed_text_on_later_pages(tmp_path):
    user, report, _ = _make_fixtures()
    app.dependency_overrides[get_current_writer] = lambda: user
    app.dependency_overrides[get_db] = lambda: _FakeDB(lambda _s: _Result([report]))
    page1_clean = "Kalimat akademik asli yang bersih. " * 340
    changed_page8 = "Kalimat jiplakan identik pada halaman delapan."
    clean_page8 = "Kalimat revisi mandiri pada halaman delapan."
    assert len(page1_clean) > 11500
    recheck = lambda c: RecheckResult(False, RECHECK_FULL, "Halaman 8") if "jiplakan" in c else RecheckResult(True, RECHECK_FULL)  # noqa: E731
    try:
        client = TestClient(app)
        with patch("app.api.v1.report_editor.rate_limiter.check", new=AsyncMock(return_value=(True, 0))), \
             patch("app.services.html_document_service.settings.UPLOAD_DIR", str(tmp_path)), \
             patch("app.api.v1.report_editor.detect_sentence_ai_signals", return_value=[]):
            with patch("app.api.v1.report_editor.recheck_replacement", side_effect=recheck) as m_fail:
                resp = client.put(
                    f"/api/v1/reports/{report.id}/document-content",
                    json={"html": f"<p>{page1_clean}</p><p>{changed_page8}</p>", "changed_text": changed_page8},
                )
            assert resp.status_code == 400 and "PARAPHRASE_TOO_SIMILAR" in resp.json()["detail"]
            m_fail.assert_called_once_with(changed_page8)
            with patch("app.api.v1.report_editor.recheck_replacement", side_effect=recheck) as m_ok:
                ok = client.put(
                    f"/api/v1/reports/{report.id}/document-content",
                    json={"html": f"<p>{page1_clean}</p><p>{clean_page8}</p>", "changed_text": clean_page8},
                )
            assert ok.status_code == 200
            m_ok.assert_called_once_with(clean_page8)
    finally:
        app.dependency_overrides.clear()
