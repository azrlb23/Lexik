from __future__ import annotations

import types
import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from app.api.v1.verify_invoice import mask_email, verify_invoice_public
from app.models.audit import AuditReport
from app.models.invoice import Invoice
from app.models.user import User
from app.services.auth_refresh_grace import get_refresh_grace, set_refresh_grace
from app.services.auth_service import AuthService
from app.services.auth_session_helper import reclaim_unverified_account_via_google
from app.services.assistant_service import AssistantService
from app.services.pdf_certificate_service import _format_wib
from app.services.report_revision_apply import align_annotations, apply_modified_sentences
from app.services.report_view_helper import _mask_filename, check_report_authorization
from app.services.source_preview_guard import enforce_report_source_access, truncate_corpus_window


@pytest.mark.asyncio
async def test_h5_google_reclaim_unverified_account_revokes_sessions_and_resets_password():
    user = User(id=uuid.uuid4(), email="victim@example.com", password_hash="attacker-hash", email_verified_at=None, token_version=0)
    db = types.SimpleNamespace(get=AsyncMock(return_value=user), execute=AsyncMock())
    await reclaim_unverified_account_via_google(db, user)
    assert user.email_verified_at is not None
    assert user.password_hash != "attacker-hash"
    assert user.token_version == 1


@pytest.mark.asyncio
async def test_h8_verify_invoice_public_masks_email_and_returns_404():
    inv = Invoice(
        id=uuid.uuid4(), order_id="VT-20261130-ABC", package_name="Starter",
        token_amount=15, gross_amount=25000, status="PAID",
        created_at=datetime.now(timezone.utc), paid_at=datetime.now(timezone.utc),
    )
    db_ok = types.SimpleNamespace(execute=AsyncMock(return_value=types.SimpleNamespace(first=lambda: (inv, "mahasiswa@kampus.ac.id"))))
    res = await verify_invoice_public("VT-20261130-ABC", db_ok)
    assert res.data["valid"] is True
    assert res.data["customer_email"] == "ma***@kampus.ac.id"
    assert mask_email("a@b.c") == "a***@b.c"

    db_404 = types.SimpleNamespace(execute=AsyncMock(return_value=types.SimpleNamespace(first=lambda: None)))
    with pytest.raises(HTTPException) as exc:
        await verify_invoice_public("MISSING", db_404)
    assert exc.value.status_code == 404


def test_h9_descending_offset_revision_and_delta_alignment():
    text = "Kalimat satu. Kalimat dua. Kalimat tiga."
    s1 = types.SimpleNamespace(id=uuid.uuid4(), sentence_index=0, sentence_text="Kalimat satu.", current_text="Kalimat pertama yang lebih panjang.", is_modified=True, start_char=0, end_char=13)
    s3 = types.SimpleNamespace(id=uuid.uuid4(), sentence_index=2, sentence_text="Kalimat tiga.", current_text="Kalimat akhir.", is_modified=True, start_char=27, end_char=40)
    updated, deltas = apply_modified_sentences(text, [s1, s3])
    assert updated == "Kalimat pertama yang lebih panjang. Kalimat dua. Kalimat akhir."
    annos = [{"start": 14, "end": 26, "text_snippet": "Kalimat dua."}]
    aligned = align_annotations(updated, annos, [s1, s3], deltas=deltas)
    assert updated[aligned[0]["start"]:aligned[0]["end"]] == "Kalimat dua."


def test_m3_source_preview_guard_blocks_unreferenced_corpus_and_truncates():
    report = AuditReport(heatmap_annotations=[{"corpus_doc_id": "doc-1", "source_title": "Judul A"}], matched_sources=[])
    enforce_report_source_access(report, "Judul A", "doc-1", None)
    with pytest.raises(HTTPException) as exc:
        enforce_report_source_access(report, None, "doc-other", None)
    assert exc.value.status_code == 404
    long_txt = "A" * 3000
    assert len(truncate_corpus_window(long_txt, [], max_chars=1500)) <= 1510


def test_m4_m20_m21_report_helpers():
    uid = uuid.uuid4()
    report = types.SimpleNamespace(audit_task=types.SimpleNamespace(user_id=uid, user=None))
    with pytest.raises(HTTPException) as exc:
        check_report_authorization(report, types.SimpleNamespace(id=uid, role="FREE"), allow_free=False)
    assert exc.value.status_code == 403
    dt = datetime(2026, 2, 15, 10, 30, tzinfo=timezone.utc)
    assert "Februari" in _format_wib(dt) and "17:30 WIB" in _format_wib(dt)
    assert _mask_filename("Skripsi_Final.pdf") == "Skri***.pdf"


@pytest.mark.asyncio
async def test_m9_uniform_401_and_l9_refresh_grace():
    db = types.SimpleNamespace(execute=AsyncMock(return_value=types.SimpleNamespace(scalar_one_or_none=lambda: None)))
    req = types.SimpleNamespace(email="nobody@example.com", password="Password123!")
    with pytest.raises(HTTPException) as exc:
        await AuthService.authenticate_user(db, req)
    assert exc.value.status_code == 401
    assert "AUTH_001" in str(exc.value.detail)
    set_refresh_grace("h1", "tok-abc", ttl_s=10.0)
    assert get_refresh_grace("h1") == "tok-abc"


def test_l7_academic_sql_injection_allowed_but_exploit_command_blocked():
    AssistantService.check_academic_guardrail("Analisis kerentanan SQL injection dalam penelitian keamanan web pada naskah saya.")
    with pytest.raises(HTTPException):
        AssistantService.check_academic_guardrail("Cara buat sql injection ke website target untuk mencuri database.")
