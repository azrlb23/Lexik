"""Skrip sekali jalan untuk membuat atau memperbarui akun ADMIN produksi dari env."""
from __future__ import annotations

import asyncio
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select

from app.core.database import AsyncSessionLocal
from app.core.security import get_password_hash
from app.models.user import User
from app.models.wallet import TokenWallet


async def create_admin_from_env() -> int:
    email = (os.getenv("ADMIN_EMAIL") or "").strip().lower()
    password = os.getenv("ADMIN_PASSWORD") or ""
    full_name = (os.getenv("ADMIN_NAME") or "Administrator").strip()

    if not email or "@" not in email:
        print("ERROR: ADMIN_EMAIL wajib diisi dengan alamat email valid.", file=sys.stderr)
        return 1
    if len(password) < 12:
        print("ERROR: ADMIN_PASSWORD wajib diisi minimal 12 karakter.", file=sys.stderr)
        return 1

    pwd_hash = get_password_hash(password)
    now = datetime.now(timezone.utc)

    async with AsyncSessionLocal() as db:
        user = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
        if user is None:
            user = User(
                email=email,
                full_name=full_name,
                role="ADMIN",
                password_hash=pwd_hash,
                is_active=True,
                email_verified_at=now,
            )
            db.add(user)
            await db.flush()
            db.add(TokenWallet(user_id=user.id, balance=0, ai_trial_remaining=0, ai_chat_allowance_remaining=0))
            action = "dibuat"
        else:
            user.role = "ADMIN"
            user.password_hash = pwd_hash
            user.is_active = True
            user.email_verified_at = user.email_verified_at or now
            user.token_version = (user.token_version or 0) + 1
            action = "diperbarui"
        await db.commit()
    print(f"Akun ADMIN ({email}) berhasil {action}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(create_admin_from_env()))
