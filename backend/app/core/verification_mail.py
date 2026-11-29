from __future__ import annotations

import html
import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from app.core.config import settings

logger = logging.getLogger(__name__)


def _smtp_connection() -> smtplib.SMTP:
    if settings.SMTP_TLS:
        server = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10)
        server.starttls()
    else:
        server = smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10)
    if settings.SMTP_USER and settings.SMTP_PASSWORD:
        server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
    return server


def send_verification_email(to_email: str, code: str, user_name: str = "Pengguna VeriText") -> bool:
    """Mengirim kode verifikasi email lewat SMTP; di luar produksi kode juga dicetak ke log server."""
    if settings.ENVIRONMENT.lower() != "production":
        print(f"\n[VERITEXT AI - VERIFIKASI EMAIL]\nKepada: {to_email}\nKode: {code}\n(Berlaku 10 sampai 20 menit)\n", flush=True)
    if not settings.SMTP_HOST or not settings.SMTP_HOST.strip():
        logger.info("SMTP_HOST tidak dikonfigurasi; kode verifikasi hanya tercatat di log server (pengembangan).")
        return False
    try:
        name, safe_code = html.escape(str(user_name)), html.escape(str(code))
        msg = MIMEMultipart("alternative")
        msg["Subject"] = "VeriText AI - Kode Verifikasi Email"
        msg["From"] = f"{settings.EMAILS_FROM_NAME} <{settings.EMAILS_FROM_EMAIL}>"
        msg["To"] = to_email
        body = (
            f'<div style="font-family:Arial,sans-serif;max-width:480px;margin:auto;padding:24px;color:#14111C">'
            f"<h2>Verifikasi email Anda</h2><p>Halo {name}, masukkan kode berikut di VeriText AI:</p>"
            f'<p style="font-size:30px;font-weight:700;letter-spacing:8px;color:#0F766E">{safe_code}</p>'
            f"<p>Kode berlaku sekitar 10 menit. Abaikan email ini bila Anda tidak mendaftar.</p></div>"
        )
        msg.attach(MIMEText(f"Halo {user_name}, kode verifikasi email Anda: {code}. Berlaku sekitar 10 menit.", "plain"))
        msg.attach(MIMEText(body, "html"))
        server = _smtp_connection()
        server.send_message(msg)
        server.quit()
        return True
    except Exception as exc:  # noqa: BLE001
        logger.warning("Gagal mengirim email verifikasi (%s)", type(exc).__name__)
        return False
