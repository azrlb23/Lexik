"""Pengujian penyimpanan sidecar peta bagian dokumen."""
from __future__ import annotations

import json
import stat
import uuid
from unittest.mock import patch

from app.engine.section_detector import SectionMap, SectionSpan
from app.engine.section_types import SectionType as S
from app.services.section_map_store import (
    SCHEMA_VERSION,
    get_or_build_section_map,
    read_section_map,
    write_section_map,
)
from app.services.text_cache import (
    cache_path_for,
    delete_cached_text,
    section_path_for,
    write_cached_text,
)


def _sample_map() -> SectionMap:
    return SectionMap(
        sections=[
            SectionSpan(0, 20, S.PENDAHULUAN, 0.9),
            SectionSpan(20, 45, S.METODE, 0.85),
        ],
        blocks=[
            SectionSpan(0, 12, S.JUDUL_BAGIAN, 0.95),
            SectionSpan(20, 30, S.JUDUL_BAGIAN, 0.9),
        ],
    )


def test_roundtrip_and_hash_mismatch_returns_none(tmp_path, monkeypatch):
    monkeypatch.setattr("app.services.text_cache.settings.UPLOAD_DIR", str(tmp_path))
    doc_id = uuid.uuid4()
    text = "BAB I PENDAHULUAN\nIsi pendahuluan penelitian.\n"
    smap = _sample_map()

    write_section_map(doc_id, smap, text)
    loaded = read_section_map(doc_id, text)
    assert loaded == smap
    assert read_section_map(doc_id, text + " tambahan") is None

    sidecar = section_path_for(doc_id)
    raw = json.loads(sidecar.read_text(encoding="utf-8"))
    assert raw["version"] == SCHEMA_VERSION
    raw["version"] = SCHEMA_VERSION + 1
    sidecar.write_text(json.dumps(raw), encoding="utf-8")
    assert read_section_map(doc_id, text) is None


def test_get_or_build_creates_sidecar_for_old_audit(tmp_path, monkeypatch):
    monkeypatch.setattr("app.services.text_cache.settings.UPLOAD_DIR", str(tmp_path))
    doc_id = uuid.uuid4()
    src = tmp_path / "old_audit.txt"
    src.write_text("BAB I PENDAHULUAN\nLatar belakang masalah penelitian ini.\n", encoding="utf-8")

    assert not section_path_for(doc_id).exists()
    built = get_or_build_section_map(doc_id, str(src), "text/plain")
    assert section_path_for(doc_id).is_file()
    assert len(built.sections) >= 1

    with patch("app.services.section_map_store.detect_sections") as mock_detect:
        cached = get_or_build_section_map(doc_id, str(src), "text/plain")
        assert cached == built
        mock_detect.assert_not_called()


def test_delete_cached_text_removes_sections_sidecar(tmp_path, monkeypatch):
    monkeypatch.setattr("app.services.text_cache.settings.UPLOAD_DIR", str(tmp_path))
    doc_id = uuid.uuid4()
    text = "Paragraf uji penghapusan cache dan sidecar."

    write_cached_text(doc_id, text)
    write_section_map(doc_id, _sample_map(), text)
    assert cache_path_for(doc_id).is_file()
    assert section_path_for(doc_id).is_file()

    delete_cached_text(doc_id)
    assert not cache_path_for(doc_id).exists()
    assert not section_path_for(doc_id).exists()


def test_get_or_build_never_raises_on_corrupt_file(tmp_path, monkeypatch):
    monkeypatch.setattr("app.services.text_cache.settings.UPLOAD_DIR", str(tmp_path))
    doc_id = uuid.uuid4()

    missing_res = get_or_build_section_map(doc_id, str(tmp_path / "missing.pdf"), "application/pdf")
    assert missing_res == SectionMap([], [])

    corrupt_pdf = tmp_path / "corrupt.pdf"
    corrupt_pdf.write_bytes(b"%PDF-1.4\n\x00\xffcorrupt-binary-stream")
    corrupt_res = get_or_build_section_map(doc_id, str(corrupt_pdf), "application/pdf")
    assert isinstance(corrupt_res, SectionMap)

    with patch("app.services.section_map_store.extract_structured_text", side_effect=RuntimeError("boom")):
        boom_res = get_or_build_section_map(doc_id, str(corrupt_pdf), "application/pdf")
        assert boom_res == SectionMap([], [])


def test_sidecar_permissions_0o600(tmp_path, monkeypatch):
    monkeypatch.setattr("app.services.text_cache.settings.UPLOAD_DIR", str(tmp_path))
    doc_id = uuid.uuid4()
    write_section_map(doc_id, _sample_map(), "Isi teks untuk uji izin berkas.")

    sidecar = section_path_for(doc_id)
    assert sidecar.is_file()
    assert stat.S_IMODE(sidecar.stat().st_mode) == 0o600
