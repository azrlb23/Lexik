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
def _test_safe_defaults():
    """Pastikan tes berjalan di mode development dengan kunci uji terisolasi dari .env."""
    overrides = {
        "ENVIRONMENT": "development",
        "SECRET_KEY": "test-secret-key-minimum-32-chars-for-unit-tests!",
        "JWT_SECRET_KEY": "test-jwt-secret-key-minimum-32-chars-unit-tests!",
        "MIDTRANS_SERVER_KEY": "SB-Mid-server-DemoServerKey1234567890",
        "SMTP_HOST": "",
        "OPENROUTER_API_KEY": "",
        "GEMINI_API_KEY": "",
        "ROUTER9_API_KEY": "",
    }
    orig = {k: getattr(settings, k) for k in overrides}
    for k, v in overrides.items():
        setattr(settings, k, v)
    yield
    for k, v in orig.items():
        setattr(settings, k, v)


@pytest.fixture(autouse=True)
def _block_smtp_connections(monkeypatch):
    """Lapis kedua: koneksi SMTP apa pun yang lolos akan gagal dan dihitung."""
    monkeypatch.setattr(smtplib, "SMTP", _BlockedSMTP)
    monkeypatch.setattr(smtplib, "SMTP_SSL", _BlockedSMTP)


def pytest_terminal_summary(terminalreporter):
    terminalreporter.write_line(f"Koneksi SMTP nyata yang diblokir selama tes: {len(BLOCKED_ATTEMPTS)}")
