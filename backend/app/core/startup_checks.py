from __future__ import annotations

import logging

from app.core.config import settings


def validate_startup_configuration() -> None:
    """Menolak konfigurasi tidak aman saat produksi dan memberi peringatan saat memakai kunci demo."""
    if settings.ENVIRONMENT.lower() == "production":
        insecure_patterns = [
            "super-secret-key-change-in-production",
            "insecure-jwt-secret-key-change-in-production",
            "veritext-ai-super-secret-key-development-minimum-32-chars!",
            "veritext-jwt-signing-secret-key-development-secure-random!",
            "secret",
            "changeme",
        ]
        sec_key = (settings.SECRET_KEY or "").strip()
        jwt_key = (settings.JWT_SECRET_KEY or "").strip()

        if (
            len(sec_key) < 32
            or len(jwt_key) < 32
            or any(pat in sec_key.lower() for pat in ["change-in-production", "development"])
            or any(pat in jwt_key.lower() for pat in ["change-in-production", "development"])
            or sec_key in insecure_patterns
            or jwt_key in insecure_patterns
        ):
            raise RuntimeError("FATAL: Insecure SECRET_KEY detected in production environment!")

        mid_key = (settings.MIDTRANS_SERVER_KEY or "").strip()
        if not mid_key or "demoserverkey" in mid_key.lower():
            raise RuntimeError("FATAL: Insecure MIDTRANS_SERVER_KEY detected in production environment!")

        if settings.ACCESS_TOKEN_EXPIRE_MINUTES > 60:
            raise RuntimeError("FATAL: ACCESS_TOKEN_EXPIRE_MINUTES must be at most 60 in production (token tidak dicabut saat logout).")

        if not (settings.SMTP_HOST or "").strip() or not (settings.SMTP_USER or "").strip() or not (settings.EMAILS_FROM_EMAIL or "").strip():
            raise RuntimeError("FATAL: SMTP_HOST, SMTP_USER, and EMAILS_FROM_EMAIL are required in production.")

    elif "demoserverkey" in (settings.MIDTRANS_SERVER_KEY or "").lower():
        logging.getLogger(__name__).warning(
            "Midtrans memakai kunci demo: webhook mudah dipalsukan bila server ini terpapar internet. "
            "Set ENVIRONMENT=production dan kunci asli sebelum dipublikasikan."
        )
