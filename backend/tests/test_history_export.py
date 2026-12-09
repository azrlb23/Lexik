from __future__ import annotations

import io
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import openpyxl
import pytest

from app.api.v1 import audits as audits_router
from app.models.audit import AuditTask
from app.services.pdf_history_service import generate_history_pdf
from app.services.xlsx_history_service import generate_history_xlsx


def test_generate_history_pdf_empty_and_populated():
    empty_pdf = generate_history_pdf("Budi Santoso", "budi@example.com", [])
    assert empty_pdf.startswith(b"%PDF")

    rows = [
        {
            "filename": "Bab1_Skripsi.docx",
            "audit_depth": "FULL",
            "status": "COMPLETED",
            "score_composite": 14.5,
            "created_at": datetime(2026, 5, 1, 10, 0, tzinfo=timezone.utc),
            "verify_url": "https://lexik.tech/verify/abc-123",
        },
        {
            "filename": "Ringkasan_Jurnal.pdf",
            "audit_depth": "TIER1_ONLY",
            "status": "FAILED",
            "score_composite": None,
            "created_at": datetime(2026, 5, 2, 12, 30, tzinfo=timezone.utc),
        },
    ]
    full_pdf = generate_history_pdf("Budi Santoso", "budi@example.com", rows)
    assert full_pdf.startswith(b"%PDF")
    assert len(full_pdf) > len(empty_pdf)
    assert b"lexik.tech/verify/abc-123" in full_pdf


def test_generate_history_xlsx_empty_and_populated():
    empty_xlsx = generate_history_xlsx("Budi Santoso", "budi@example.com", [])
    wb_empty = openpyxl.load_workbook(io.BytesIO(empty_xlsx))
    ws_empty = wb_empty.active
    assert ws_empty["B1"].value == "RIWAYAT PEMERIKSAAN"
    assert "Belum ada riwayat" in str(ws_empty["A6"].value)

    rows = [
        {
            "filename": "Bab1_Skripsi.docx",
            "audit_depth": "FULL",
            "status": "COMPLETED",
            "score_composite": 14.5,
            "created_at": datetime(2026, 5, 1, 10, 0, tzinfo=timezone.utc),
            "verify_url": "https://lexik.tech/verify/abc-123",
        },
        {
            "filename": "=cmd|'calc'!A0",
            "audit_depth": "TIER1_ONLY",
            "status": "FAILED",
            "score_composite": None,
            "created_at": datetime(2026, 5, 2, 12, 30, tzinfo=timezone.utc),
        },
    ]
    full_xlsx = generate_history_xlsx("Budi Santoso", "budi@example.com", rows)
    wb = openpyxl.load_workbook(io.BytesIO(full_xlsx))
    ws = wb.active
    assert ws["B1"].value == "RIWAYAT PEMERIKSAAN"
    assert ws["B6"].hyperlink is not None
    assert ws["B6"].hyperlink.target == "https://lexik.tech/verify/abc-123"
    assert str(ws["B7"].value).startswith("'=cmd|")
    assert ws["D6"].value == "Selesai"
    assert ws["D7"].value == "Gagal"


@pytest.mark.asyncio
async def test_export_audit_history_pdf_csv_and_xlsx_filenames():
    uid = uuid.uuid4()
    v_uuid = uuid.uuid4()
    task = AuditTask(
        id=uuid.uuid4(),
        user_id=uid,
        document_id=uuid.uuid4(),
        audit_depth="FULL",
        status="COMPLETED",
        progress_pct=100,
        started_at=datetime(2026, 5, 1, 8, 0, tzinfo=timezone.utc),
        completed_at=datetime(2026, 5, 1, 8, 2, tzinfo=timezone.utc),
        created_at=datetime(2026, 5, 1, 8, 0, tzinfo=timezone.utc),
    )
    res = MagicMock()
    res.all.return_value = [(task, "Naskah_Final.docx", Decimal("18.40"), v_uuid)]
    db = MagicMock(execute=AsyncMock(return_value=res))
    user = SimpleNamespace(id=uid, full_name="Sari Dewi", email="sari@example.com")

    pdf_resp = await audits_router.export_audit_history_pdf(current_user=user, db=db)
    assert pdf_resp.media_type == "application/pdf"
    assert 'filename="Riwayat_Audit_Lexik.pdf"' in pdf_resp.headers["content-disposition"]
    assert pdf_resp.body.startswith(b"%PDF")

    csv_resp = await audits_router.export_audit_history_csv(current_user=user, db=db)
    assert csv_resp.media_type == "text/csv"
    assert 'filename="Riwayat_Audit_Lexik.csv"' in csv_resp.headers["content-disposition"]
    csv_text = csv_resp.body.decode("utf-8")
    assert "Naskah_Final.docx" in csv_text and "18.4" in csv_text

    xlsx_resp = await audits_router.export_audit_history_xlsx(current_user=user, db=db)
    assert xlsx_resp.media_type == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    assert 'filename="Riwayat_Audit_Lexik.xlsx"' in xlsx_resp.headers["content-disposition"]
    wb = openpyxl.load_workbook(io.BytesIO(xlsx_resp.body))
    ws = wb.active
    assert ws["B6"].value == "Naskah_Final.docx"
    assert ws["B6"].hyperlink is not None
    assert f"/verify/{v_uuid}" in ws["B6"].hyperlink.target
