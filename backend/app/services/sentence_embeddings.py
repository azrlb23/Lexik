from __future__ import annotations

import asyncio
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.engine.tier2_semantic import SemanticEngine
from app.models.audit import AuditSentence

_COLUMNS = (AuditSentence.id, AuditSentence.sentence_text, AuditSentence.current_text, AuditSentence.is_modified)


def active_text(sentence_text: str | None, current_text: str | None, is_modified: bool | None) -> str:
    return (current_text or "").strip() if is_modified else (current_text or sentence_text or "").strip()


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embedding MiniLM ternormalisasi (sama dengan Tier 2) untuk kalimat naskah."""
    return SemanticEngine().embed_sentences(texts) if texts else []


def _pending(rows: list[Any]) -> tuple[list[Any], list[str]]:
    ids, texts = [], []
    for sid, raw, cur, mod in rows:
        if txt := active_text(raw, cur, mod):
            ids.append(sid)
            texts.append(txt)
    return ids, texts


async def ensure_task_embeddings(db: AsyncSession, task_id) -> int:
    """Menghitung embedding kalimat yang belum punya (audit lama atau kalimat yang baru diganti). Mengembalikan jumlahnya."""
    rows = (await db.execute(select(*_COLUMNS).where(AuditSentence.audit_task_id == task_id, AuditSentence.embedding.is_(None)))).all()
    ids, texts = _pending(rows)
    if not ids:
        return 0
    vectors = await asyncio.to_thread(embed_texts, texts)
    await db.execute(update(AuditSentence), [{"id": sid, "embedding": vec} for sid, vec in zip(ids, vectors)])
    await db.commit()
    return len(ids)


def index_task_sentences_sync(db: Any, task_id) -> int:
    """Versi sinkron untuk worker: dipanggil setelah audit selesai agar Asisten langsung siap."""
    rows = db.execute(select(*_COLUMNS).where(AuditSentence.audit_task_id == task_id, AuditSentence.embedding.is_(None))).all()
    ids, texts = _pending(rows)
    if not ids:
        return 0
    vectors = embed_texts(texts)
    db.execute(update(AuditSentence), [{"id": sid, "embedding": vec} for sid, vec in zip(ids, vectors)])
    db.commit()
    return len(ids)
