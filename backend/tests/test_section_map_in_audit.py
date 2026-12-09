from __future__ import annotations

import uuid
from pathlib import Path
from unittest.mock import MagicMock, patch

from docx import Document as DocxDocument

from app.core.config import settings
from app.engine.section_types import SectionType
from app.models.audit import AuditSentence, AuditTask
from app.models.document import Document
from app.services.section_map_store import read_section_map
from app.services.text_cache import read_cached_text, section_path_for
from app.workers import tasks as worker_tasks


class _Query:
    def __init__(self, model, task, doc, sentences):
        self.model, self.task, self.doc, self.sentences = model, task, doc, sentences

    def filter(self, *_args):
        return self

    def first(self):
        return self.task if self.model is AuditTask else (self.doc if self.model is Document else None)

    def delete(self):
        return 0

    def all(self):
        return self.sentences if self.model is AuditSentence else []


class _SyncDB:
    def __init__(self, task, doc):
        self.task, self.doc, self.sentences = task, doc, []

    def query(self, model):
        return _Query(model, self.task, self.doc, self.sentences)

    def add(self, obj):
        if isinstance(obj, AuditSentence):
            self.sentences.append(obj)

    def commit(self):
        pass

    def rollback(self):
        pass


def _run_pipeline_with_file(tmp_path: Path, filename: str, mime: str, monkeypatch):
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))
    task_id, doc_id = uuid.uuid4(), uuid.uuid4()
    task = AuditTask(id=task_id, document_id=doc_id, user_id=uuid.uuid4(), audit_depth="FULL", status="QUEUED")
    doc = Document(
        id=doc_id, user_id=task.user_id, original_filename=filename,
        stored_filename=filename, mime_type=mime,
    )
    fake_result = MagicMock(
        score_lexical=10.0, score_semantic=15.0, score_stylometric=5.0, score_composite=11.0,
        web_scan_available=True, matched_sources=[], heatmap_annotations=[],
    )
    with (
        patch.object(worker_tasks, "load_corpus_indexes", return_value=({}, [])),
        patch.object(worker_tasks.HybridAggregator, "run_pipeline", return_value=fake_result),
        patch.object(worker_tasks, "index_task_sentences_sync"),
    ):
        res = worker_tasks.execute_audit_pipeline(_SyncDB(task, doc), str(task_id), str(doc_id))
    return doc_id, res


def test_audit_builds_valid_section_map_sidecar_for_docx(tmp_path, monkeypatch):
    docx_path = tmp_path / "naskah.docx"
    word_doc = DocxDocument()
    word_doc.add_heading("BAB I PENDAHULUAN", level=1)
    word_doc.add_paragraph("Sistem ini menganalisis kemiripan teks akademik secara terstruktur.")
    word_doc.add_heading("DAFTAR PUSTAKA", level=1)
    word_doc.add_paragraph("Santoso, B. (2024). Deteksi Plagiarisme Modern.")
    word_doc.save(str(docx_path))

    mime = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    doc_id, res = _run_pipeline_with_file(tmp_path, "naskah.docx", mime, monkeypatch)

    assert res["status"] == "SUCCESS"
    assert section_path_for(doc_id).is_file()
    cached = read_cached_text(doc_id)
    assert cached is not None
    smap = read_section_map(doc_id, cached)
    assert smap is not None
    types = {s.type for s in smap.sections}
    assert SectionType.PENDAHULUAN in types
    assert SectionType.DAFTAR_PUSTAKA in types


def test_audit_succeeds_when_detect_sections_raises(tmp_path, monkeypatch):
    txt_path = tmp_path / "draft.txt"
    txt_path.write_text("BAB I PENDAHULUAN\n\nParagraf pembuka penelitian.", encoding="utf-8")

    with patch("app.workers.audit_section_map.detect_sections", side_effect=RuntimeError("detector boom")):
        doc_id, res = _run_pipeline_with_file(tmp_path, "draft.txt", "text/plain", monkeypatch)

    assert res["status"] == "SUCCESS"
    assert not section_path_for(doc_id).exists()
