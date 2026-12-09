from __future__ import annotations

from typing import Any

from sqlalchemy import func

from app.models.corpus import CorpusDocument, LexicalFingerprint
from app.workers.corpus_candidates import LEXICAL_CANDIDATE_DOCS, top_candidates

HASH_BATCH = 5000


def _batches(items: list[int], size: int = HASH_BATCH):
    for i in range(0, len(items), size):
        yield items[i : i + size]


def score_docs(db: Any, doc_hashes: list[int]) -> dict[str, float]:
    """Skor kelangkaan per dokumen, dihitung di database tanpa menarik baris sidik jari ke memori.

    Sama dengan skor `pick_candidate_docs`: tiap dokumen memperoleh jumlah 1/df atas sidik jari berbeda yang
    dibagikannya dengan naskah (df = banyaknya dokumen INDEXED yang memuat sidik jari itu).
    """
    scores: dict[str, float] = {}
    for batch in _batches(doc_hashes):
        pairs = (
            db.query(LexicalFingerprint.fingerprint_hash.label("h"), LexicalFingerprint.corpus_doc_id.label("d"))
            .join(CorpusDocument, LexicalFingerprint.corpus_doc_id == CorpusDocument.id)
            .filter(CorpusDocument.status == "INDEXED", LexicalFingerprint.fingerprint_hash.in_(batch))
            .distinct()
            .cte("pairs")
        )
        freq = db.query(pairs.c.h.label("h"), func.count().label("n")).group_by(pairs.c.h).cte("freq")
        rows = (
            db.query(pairs.c.d, func.sum(1.0 / freq.c.n))
            .join(freq, freq.c.h == pairs.c.h)
            .group_by(pairs.c.d)
            .all()
        )
        for doc_id, score in rows:
            key = str(doc_id)
            scores[key] = scores.get(key, 0.0) + float(score)
    return scores


def score_candidate_docs(db: Any, doc_hashes: list[int], limit: int = LEXICAL_CANDIDATE_DOCS) -> set[str]:
    """Memilih `limit` dokumen kandidat teratas menurut skor kelangkaan."""
    return top_candidates(score_docs(db, doc_hashes), limit)


def fetch_candidate_rows(db: Any, doc_hashes: list[int], candidate_ids: list[Any]) -> list[tuple]:
    """Mengambil baris sidik jari lengkap hanya untuk dokumen kandidat dan sidik jari milik naskah."""
    if not candidate_ids:
        return []
    rows: list[tuple] = []
    for batch in _batches(doc_hashes, 4000):
        rows.extend(
            db.query(
                LexicalFingerprint.fingerprint_hash,
                LexicalFingerprint.corpus_doc_id,
                LexicalFingerprint.position_start,
                CorpusDocument.title,
                CorpusDocument.category,
            )
            .join(CorpusDocument, LexicalFingerprint.corpus_doc_id == CorpusDocument.id)
            .filter(
                CorpusDocument.status == "INDEXED",
                LexicalFingerprint.corpus_doc_id.in_(candidate_ids),
                LexicalFingerprint.fingerprint_hash.in_(batch),
            )
            .all()
        )
    return rows
