from __future__ import annotations

from fastapi import HTTPException

from app.models.wallet import TokenWallet

PREMIUM_DETAIL = "PREMIUM_REQUIRED: Fitur parafrase hanya tersedia untuk akun Premium."
TRIAL_DETAIL = "CHAT_002: Batas kuota Trial AI Chatbot/Parafrase (3x) untuk Free User telah habis."
TOKEN_DETAIL = "AUDIT_001: Saldo token tidak mencukupi."

FREE_TRIAL_MODES = frozenset({"CHAT", "SENTENCE", "PARAGRAPH"})
UNITS_PER_TOKEN = 10
FULL_PAGE_UNITS = 5


def units_for_mode(mode: str | None) -> int:
    """Chat, kalimat, dan paragraf = 1 interaksi; satu halaman penuh = 5 (1 token untuk 2 halaman)."""
    return FULL_PAGE_UNITS if (mode or "CHAT").strip().upper() == "FULL_PAGE" else 1


def _role(user) -> str:
    return str(getattr(user, "role", "FREE") or "FREE").upper()


def check_available(user, wallet: TokenWallet | None, mode: str = "CHAT") -> None:
    mode_upper = (mode or "CHAT").strip().upper()
    role = _role(user)
    if mode_upper not in FREE_TRIAL_MODES and role == "FREE":
        raise HTTPException(status_code=403, detail=PREMIUM_DETAIL)
    if ((wallet.ai_trial_remaining or 0) if wallet else 0) > 0:
        return
    if role == "FREE":
        raise HTTPException(status_code=402, detail=TRIAL_DETAIL)
    balance = (wallet.balance or 0) if wallet else 0
    allowance = (wallet.ai_chat_allowance_remaining or 0) if wallet else 0
    if allowance < units_for_mode(mode_upper) and balance < 1:
        raise HTTPException(status_code=402, detail=TOKEN_DETAIL)


def consume(user, wallet: TokenWallet, mode: str = "CHAT") -> tuple[int, int, int, bool]:
    """Memotong kuota: trial dulu, lalu jatah interaksi, lalu 1 token menambah 10 interaksi."""
    mode_upper = (mode or "CHAT").strip().upper()
    role = _role(user)
    if mode_upper not in FREE_TRIAL_MODES and role == "FREE":
        raise HTTPException(status_code=403, detail=PREMIUM_DETAIL)
    trial, balance, allowance = wallet.ai_trial_remaining or 0, wallet.balance or 0, wallet.ai_chat_allowance_remaining or 0
    if trial > 0:
        wallet.ai_trial_remaining = trial - 1
        return (wallet.ai_trial_remaining, balance, allowance, False)
    if role == "FREE":
        raise HTTPException(status_code=402, detail=TRIAL_DETAIL)
    units = units_for_mode(mode_upper)
    if allowance >= units:
        wallet.ai_chat_allowance_remaining = allowance - units
        return (0, balance, wallet.ai_chat_allowance_remaining, False)
    if balance < 1:
        raise HTTPException(status_code=402, detail=TOKEN_DETAIL)
    wallet.balance = balance - 1
    wallet.ai_chat_allowance_remaining = allowance + UNITS_PER_TOKEN - units
    return (0, wallet.balance, wallet.ai_chat_allowance_remaining, True)
