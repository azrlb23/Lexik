from __future__ import annotations

from pydantic_settings import BaseSettings


class SecuritySettingsMixin(BaseSettings):
    """Konfigurasi keamanan, autentikasi, pembayaran, dan SMTP."""

    # Security & Tokens (wajib diisi di production; kosong memicu gagal startup)
    SECRET_KEY: str = ""
    JWT_SECRET_KEY: str = ""
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Payment Gateway (Midtrans)
    MIDTRANS_SERVER_KEY: str = ""
    MIDTRANS_SIGNATURE_KEY: str = ""
    MIDTRANS_CLIENT_KEY: str = ""
    MIDTRANS_IS_PRODUCTION: bool = False
    MIDTRANS_MERCHANT_ID: str = ""

    # Google OAuth 2.0 (Google Sign-In)
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = "http://localhost:8000/api/v1/auth/google/callback"

    # SMTP Email Configuration (Password Reset & Verifikasi Email)
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_TLS: bool = True
    EMAILS_FROM_EMAIL: str = ""
    EMAILS_FROM_NAME: str = "VeriText AI"
