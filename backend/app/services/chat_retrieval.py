from __future__ import annotations

import asyncio
from collections import OrderedDict
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.engine.hybrid_retriever import SentenceIndex, retrieve
from app.engine.tier2_reranker import SemanticReranker
from app.models.audit import AuditSentence
from app.services.sentence_embeddings import embed_texts, ensure_task_embeddings

CANDIDATES = 24
USE_RERANKER = True
MIN_RERANK: float | None = None
_CACHE_LIMIT = 24
_cache: OrderedDict[tuple, SentenceIndex] = OrderedDict()


def _cached_index(key: tuple, texts: list[str], with_embeddings: bool) -> SentenceIndex:
    """Indeks BM25 (dan embedding untuk naskah tanpa audit) disimpan sementara agar tidak dibangun ulang tiap pesan."""
    if key in _cache:
        _cache.move_to_end(key)
        return _cache[key]
    index = SentenceIndex(texts, embed_texts(texts) if with_embeddings else None)
    _cache[key] = index
    while len(_cache) > _CACHE_LIMIT:
        _cache.popitem(last=False)
    return index


def _reranker() -> Any:
    return SemanticReranker if USE_RERANKER and SemanticReranker.get_model() is not None else None


async def rank_audited(db: AsyncSession, task_id, entries: list[tuple[Any, str]], query: str, query_emb: list[float], top_k: int) -> list[int]:
    """Kalimat naskah teraudit: makna lewat pgvector (embedding tersimpan), kata lewat BM25, lalu reranker."""
    await ensure_task_embeddings(db, task_id)
    position = {str(sid): i for i, (sid, _) in enumerate(entries)}
    rows = (await db.execute(
        select(AuditSentence.id).where(AuditSentence.audit_task_id == task_id, AuditSentence.embedding.is_not(None))
        .order_by(AuditSentence.embedding.cosine_distance(query_emb)).limit(CANDIDATES)
    )).scalars().all()
    dense = [position[str(r)] for r in rows if str(r) in position]
    texts = [t for _, t in entries]
    index = await asyncio.to_thread(_cached_index, ("task", str(task_id), hash(tuple(texts))), texts, False)
    hits = await asyncio.to_thread(retrieve, index, query, None, top_k, CANDIDATES, _reranker(), MIN_RERANK, dense)
    return sorted(h.index for h in hits)


def rank_in_memory(doc_key: str, texts: list[str], query: str, query_emb: list[float], top_k: int) -> list[int]:
    """Naskah yang belum diaudit: indeks dibangun di memori (dengan cache) memakai cara pencarian yang sama."""
    index = _cached_index(("doc", doc_key, hash(tuple(texts))), texts, True)
    return sorted(h.index for h in retrieve(index, query, query_emb, top_k, CANDIDATES, _reranker(), MIN_RERANK))
