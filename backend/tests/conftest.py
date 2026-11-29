"""Konfigurasi tes: tidak pernah mengirim email sungguhan walau `.env` berisi SMTP asli."""
from __future__ import annotations

import smtplib

import pytest

from app.core.config import settings

BLOCKED_ATTEMPTS: list[str] = []


class _BlockedSMTP:
    def __init__(self, host: str = "", *args, **kwargs) -> None:
        BLOCKED_ATTEMPTS.append(str(host))
        raise ConnectionRefusedError("SMTP diblokir selama tes")


@pytest.fixture(scope="session", autouse=True)
def _no_real_smtp_host():
    """Mengosongkan SMTP_HOST selama sesi: kode pengirim email berhenti sebelum membuka koneksi."""
    original = settings.SMTP_HOST
    settings.SMTP_HOST = ""
    yield
    settings.SMTP_HOST = original


@pytest.fixture(autouse=True)
def _block_smtp_connections(monkeypatch):
    """Lapis kedua: koneksi SMTP apa pun yang lolos akan gagal dan dihitung."""
    monkeypatch.setattr(smtplib, "SMTP", _BlockedSMTP)
    monkeypatch.setattr(smtplib, "SMTP_SSL", _BlockedSMTP)


def pytest_terminal_summary(terminalreporter):
    terminalreporter.write_line(f"Koneksi SMTP nyata yang diblokir selama tes: {len(BLOCKED_ATTEMPTS)}")
