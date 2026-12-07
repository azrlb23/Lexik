from __future__ import annotations

from datetime import datetime, timezone
import os
import sys
import uuid
from unittest.mock import AsyncMock, patch

import docx
from docx.shared import Pt
from fastapi.testclient import TestClient

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app.api.deps import get_current_user, get_current_writer
from app.core.database import get_db
from app.main import app
from app.models.audit import AuditReport, AuditSentence, AuditTask
from app.models.document import Document
from app.models.user import User
from app.services.paraphrase_recheck import RECHECK_FULL, RecheckResult
from app.services.working_docx_store import working_docx_path


class _Result:
    def __init__(self, items=None): self._items = items or []
    def scalar_one_or_none(self): return self._items[0] if self._items else None
    def scalars(self): return self
    def all(self): return list(self._items)


class _FakeDB:
    def __init__(self, exec_fn): self._exec_fn = exec_fn
    async def execute(self, stmt): return self._exec_fn(stmt)
    async def commit(self): pass


def _make_docx_fixture(tmp_path):
    now = datetime.now(timezone.utc)
    src = tmp_path / "source.docx"
    d = docx.Document()
    d.sections[0].header.paragraphs[0].text = "Header Skripsi"
    p0 = d.add_paragraph()
    p0.paragraph_format.left_indent, p0.paragraph_format.first_line_indent = Pt(36), Pt(-18)
    r0 = p0.add_run("Kalimat lama yang akan diperbaiki.")
    r0.font.name, r0.font.size = "Times New Roman", Pt(12)
    d.add_paragraph("Paragraf kedua bersih.")
    tbl = d.add_table(rows=2, cols=2)
    tbl.cell(0, 0).text, tbl.cell(1, 0).text = "Kolom A", "Isi awal"
    d.save(str(src))

    user = User(id=uuid.uuid4(), full_name="Penulis", email="p@kampus.ac.id", role="PREMIUM", email_verified_at=now)
    doc_row = Document(id=uuid.uuid4(), user_id=user.id, original_filename="source.docx", stored_filename="source.docx", file_size_bytes=1024, mime_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    task = AuditTask(id=uuid.uuid4(), document_id=doc_row.id, user_id=user.id, status="COMPLETED", user=user, document=doc_row, sentences=[])
    sent0 = AuditSentence(id=uuid.uuid4(), audit_task_id=task.id, sentence_index=0, start_char=0, end_char=34, sentence_text="Kalimat lama yang akan diperbaiki.", current_text="Kalimat lama yang akan diperbaiki.", similarity_score=80.0, match_type="RED")
    sent1 = AuditSentence(id=uuid.uuid4(), audit_task_id=task.id, sentence_index=1, start_char=35, end_char=57, sentence_text="Paragraf kedua bersih.", current_text="Paragraf kedua bersih.", similarity_score=0.0, match_type="NONE")
    task.sentences = [sent0, sent1]
    report = AuditReport(
        id=uuid.uuid4(), audit_task_id=task.id, verification_uuid=uuid.uuid4(), score_composite=40.0, generated_at=now, audit_task=task,
        heatmap_annotations=[{"start": 0, "end": 34, "tier": "T1", "color": "RED", "similarity": 80.0, "text_snippet": "Kalimat lama yang akan diperbaiki.", "sentence_id": str(sent0.id)}],
    )
    return user, report, [sent0, sent1]


def test_blocks_get_patch_table_and_reset(tmp_path):
    user, report, sents = _make_docx_fixture(tmp_path)
    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_current_writer] = lambda: user
    app.dependency_overrides[get_db] = lambda: _FakeDB(lambda s: _Result([report] if "FROM audit_reports" in str(s) else sents))
    try:
        client = TestClient(app)
        with patch("app.services.working_docx_store.settings.UPLOAD_DIR", str(tmp_path)), \
             patch("app.core.config.settings.UPLOAD_DIR", str(tmp_path)), \
             patch("app.api.v1.report_blocks_api.rate_limiter.check", new=AsyncMock(return_value=(True, 0))):
            got = client.get(f"/api/v1/reports/{report.id}/blocks?page=1&page_size=2")
            assert got.status_code == 200
            pdata = got.json()["data"]
            assert pdata["has_working_docx"] is True and pdata["total_blocks"] == 3 and pdata["total_pages"] == 2
            assert pdata["default_font"] == "Times New Roman"
            assert len(pdata["headers"]) == 1 and len(pdata["blocks"]) == 2
            bp0 = pdata["blocks"][0]
            assert bp0["style"]["fontFamily"] == "Times New Roman" and bp0["style"]["marginLeftPt"] == 36.0
            assert len(bp0["annotations"]) == 1 and bp0["annotations"][0]["color"] == "RED"

            with patch("app.api.v1.report_blocks_api.recheck_replacement", return_value=RecheckResult(False, RECHECK_FULL, "Sama")):
                bad = client.patch(f"/api/v1/reports/{report.id}/blocks/body:p:0", json={"html": "<p>Jiplakan persis.</p>"})
            assert bad.status_code == 400 and "PARAPHRASE_TOO_SIMILAR" in bad.json()["detail"]

            with patch("app.api.v1.report_blocks_api.recheck_replacement", return_value=RecheckResult(True, RECHECK_FULL)), \
                 patch("app.api.v1.report_blocks_api.detect_sentence_ai_signals", return_value=[]):
                ok = client.patch(f"/api/v1/reports/{report.id}/blocks/body:p:0", json={"html": "<p>Kalimat <b>mandiri</b> yang baru.</p>"})
            assert ok.status_code == 200
            od = ok.json()["data"]
            assert od["plagiarism_passed"] is True and od["new_composite_score"] < 40.0
            wdoc = docx.Document(str(working_docx_path(report.id)))
            wp0 = wdoc.paragraphs[0]
            assert wp0.text == "Kalimat mandiri yang baru."
            assert wp0.paragraph_format.left_indent == Pt(36) and wp0.runs[0].font.name == "Times New Roman"

            t_add = client.post(f"/api/v1/reports/{report.id}/tables/body:tbl:0", json={"action": "add_row", "index": 1})
            assert t_add.status_code == 200 and len(t_add.json()["data"]["rows"]) == 3
            t_cell = client.post(f"/api/v1/reports/{report.id}/tables/body:tbl:0", json={"action": "update_cell", "row_idx": 1, "col_idx": 0, "html": "<b>Sel baru</b>"})
            assert t_cell.status_code == 200 and t_cell.json()["data"]["rows"][1][0]["text"] == "Sel baru"

            rst_blk = client.post(f"/api/v1/reports/{report.id}/reset", json={"block_id": "body:p:0"})
            assert rst_blk.status_code == 200 and rst_blk.json()["data"]["text"] == "Kalimat lama yang akan diperbaiki."
            assert sents[0].current_text == "Kalimat lama yang akan diperbaiki." and sents[0].is_modified is False
            assert docx.Document(str(working_docx_path(report.id))).paragraphs[0].text == "Kalimat lama yang akan diperbaiki."

            rst_all = client.post(f"/api/v1/reports/{report.id}/reset", json={})
            assert rst_all.status_code == 200 and len(docx.Document(str(working_docx_path(report.id))).tables[0].rows) == 2
    finally:
        app.dependency_overrides.clear()


def test_apply_paraphrase_patches_working_docx(tmp_path):
    user, report, sents = _make_docx_fixture(tmp_path)
    app.dependency_overrides[get_current_writer] = lambda: user
    app.dependency_overrides[get_db] = lambda: _FakeDB(lambda s: _Result([report] if "FROM audit_reports" in str(s) else sents))
    try:
        client = TestClient(app)
        with patch("app.services.working_docx_store.settings.UPLOAD_DIR", str(tmp_path)), \
             patch("app.api.v1.chat_paraphrase.rate_limiter.check", new=AsyncMock(return_value=(True, 0))), \
             patch("app.api.v1.chat_paraphrase.recheck_replacement", return_value=RecheckResult(True, RECHECK_FULL)), \
             patch("app.services.paraphrase_helper.detect_sentence_ai_signals", return_value=[]):
            resp = client.post("/api/v1/chat/apply-paraphrase", json={"sentence_id": str(sents[0].id), "mode": "SENTENCE", "selected_text": "Kalimat parafrase mandiri yang ringkas."})
            assert resp.status_code == 200
            assert docx.Document(str(working_docx_path(report.id))).paragraphs[0].text == "Kalimat parafrase mandiri yang ringkas."
    finally:
        app.dependency_overrides.clear()
