from __future__ import annotations

from sqlalchemy import delete, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.session import Session
from app.models.user import User


async def end_all_sessions(db: AsyncSession, user_id) -> None:
    """Menghapus semua sesi refresh dan mencabut semua token akses (belum commit)."""
    await db.execute(delete(Session).where(Session.user_id == user_id))
    await db.execute(update(User).where(User.id == user_id).values(token_version=User.token_version + 1))


async def revoke_access_tokens(db: AsyncSession, user_id) -> None:
    """Mencabut semua token akses pengguna lalu commit (dipakai saat logout)."""
    await db.execute(update(User).where(User.id == user_id).values(token_version=User.token_version + 1))
    await db.commit()
