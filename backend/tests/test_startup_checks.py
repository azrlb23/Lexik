from __future__ import annotations

import pytest

from app.core.config import Settings, settings
from app.core.startup_checks import validate_startup_configuration


def test_default_settings_are_production_safe():
    fresh = Settings(_env_file=None)
    assert fresh.ENVIRONMENT == "production"
    assert fresh.DEBUG is False
    assert fresh.SECRET_KEY == ""
    assert fresh.JWT_SECRET_KEY == ""
    assert fresh.MIDTRANS_SERVER_KEY == ""
    assert fresh.ACCESS_TOKEN_EXPIRE_MINUTES == 15
    assert fresh.GEMINI_MODEL == "gemini-3.6-flash"


def test_startup_rejects_missing_secrets_in_production(monkeypatch):
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    monkeypatch.setattr(settings, "SECRET_KEY", "")
    monkeypatch.setattr(settings, "JWT_SECRET_KEY", "")
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        validate_startup_configuration()


def test_startup_rejects_missing_smtp_in_production(monkeypatch):
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    monkeypatch.setattr(settings, "SECRET_KEY", "a" * 40)
    monkeypatch.setattr(settings, "JWT_SECRET_KEY", "b" * 40)
    monkeypatch.setattr(settings, "MIDTRANS_SERVER_KEY", "Mid-server-RealProdKey12345")
    monkeypatch.setattr(settings, "ACCESS_TOKEN_EXPIRE_MINUTES", 15)
    monkeypatch.setattr(settings, "SMTP_HOST", "")
    with pytest.raises(RuntimeError, match="SMTP_HOST"):
        validate_startup_configuration()


def test_startup_accepts_complete_production_config(monkeypatch):
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    monkeypatch.setattr(settings, "SECRET_KEY", "a" * 40)
    monkeypatch.setattr(settings, "JWT_SECRET_KEY", "b" * 40)
    monkeypatch.setattr(settings, "MIDTRANS_SERVER_KEY", "Mid-server-RealProdKey12345")
    monkeypatch.setattr(settings, "ACCESS_TOKEN_EXPIRE_MINUTES", 15)
    monkeypatch.setattr(settings, "SMTP_HOST", "smtp.example.com")
    monkeypatch.setattr(settings, "SMTP_USER", "mailer@example.com")
    monkeypatch.setattr(settings, "EMAILS_FROM_EMAIL", "no-reply@example.com")
    validate_startup_configuration()
