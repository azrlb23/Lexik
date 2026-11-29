from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Any

from app.engine.preprocessor import TextPreprocessor
from app.engine.tier1_filters import STOPWORDS

BM25_K1 = 1.4
BM25_B = 0.75
RRF_K = 60
_SUFFIXES = ("kan", "nya", "lah", "kah", "an", "i")
_PREFIXES = ("meng", "peng", "meny", "peny", "mem", "pem", "men", "pen", "ber", "ter", "per", "di", "ke", "se", "me", "pe")
_ANAPHORA_RE = re.compile(r"\b(itu|tersebut|tadi|ini|nomor|no\.?|yang tadi|lanjut\w*|selanjutnya|kenapa|mengapa|bagaimana dengan)\b", re.IGNORECASE)


def light_stem(token: str) -> str:
    """Pemotongan imbuhan ringan bahasa Indonesia (awalan terpanjang dulu, lalu akhiran) agar 'pengujian', 'menguji', dan 'diuji' bertemu."""
    word = token
    if len(word) > 4:
        for pre in _PREFIXES:
            if word.startswith(pre) and len(word) - len(pre) >= 3:
                word = word[len(pre):]
                break
    for suf in _SUFFIXES:
        if word.endswith(suf) and len(word) - len(suf) >= 3:
            word = word[: -len(suf)]
            break
    return word


def tokenize(text: str) -> list[str]:
    return [light_stem(w) for w in TextPreprocessor.tokenize_words(text) if len(w) >= 3 and w not in STOPWORDS]


def contextualize_query(question: str, history: list[tuple[str, str]] | None) -> str:
    """Pertanyaan pendek atau yang merujuk pembicaraan sebelumnya digabung dengan pertanyaan pengguna sebelumnya."""
    words = (question or "").split()
    if not history or (len(words) >= 9 and not _ANAPHORA_RE.search(question or "")):
        return question
    previous = next((text for role, text in reversed(history) if role == "USER" and text.strip() != (question or "").strip()), "")
    return f"{previous[:300]} {question}".strip() if previous else question


@dataclass
class SentenceIndex:
    """Indeks dalam memori atas kalimat sebuah naskah: BM25 dan (opsional) embedding yang sudah dinormalisasi."""

    texts: list[str]
    embeddings: Any = None
    tokens: list[list[str]] = field(default_factory=list)
    df: dict[str, int] = field(default_factory=dict)
    avgdl: float = 1.0

    def __post_init__(self) -> None:
        self.tokens = [tokenize(t) for t in self.texts]
        for toks in self.tokens:
            for w in set(toks):
                self.df[w] = self.df.get(w, 0) + 1
        self.avgdl = max(1.0, sum(len(t) for t in self.tokens) / max(1, len(self.tokens)))

    def bm25(self, query: str) -> list[float]:
        q = tokenize(query)
        n = len(self.texts)
        scores = [0.0] * n
        for term in set(q):
            df = self.df.get(term, 0)
            if not df:
                continue
            idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
            for i, toks in enumerate(self.tokens):
                tf = toks.count(term)
                if tf:
                    scores[i] += idf * tf * (BM25_K1 + 1) / (tf + BM25_K1 * (1 - BM25_B + BM25_B * len(toks) / self.avgdl))
        return scores

    def dense(self, query_embedding: list[float]) -> list[float]:
        if self.embeddings is None:
            return [0.0] * len(self.texts)
        import numpy as np

        return (np.asarray(self.embeddings, dtype="float32") @ np.asarray(query_embedding, dtype="float32")).tolist()


def _rank(scores: list[float], limit: int) -> list[int]:
    return [i for i in sorted(range(len(scores)), key=lambda j: scores[j], reverse=True)[:limit] if scores[i] > 0]


def rrf_fuse(rankings: list[list[int]], k: int = RRF_K) -> list[tuple[int, float]]:
    """Reciprocal Rank Fusion: menggabungkan peringkat tanpa perlu menyamakan skala skor."""
    fused: dict[int, float] = {}
    for ranking in rankings:
        for pos, idx in enumerate(ranking):
            fused[idx] = fused.get(idx, 0.0) + 1.0 / (k + pos + 1)
    return sorted(fused.items(), key=lambda kv: kv[1], reverse=True)


@dataclass
class Hit:
    index: int
    score: float
    rerank: float | None = None


def retrieve(
    index: SentenceIndex, query: str, query_embedding: list[float] | None = None, top_k: int = 8,
    candidate_k: int = 24, reranker: Any = None, min_rerank: float | None = None, dense_ranking: list[int] | None = None,
) -> list[Hit]:
    """Pencarian hibrida: BM25 dan kemiripan makna digabung RRF, lalu (opsional) diurutkan ulang cross-encoder."""
    rankings = [_rank(index.bm25(query), candidate_k)]
    if dense_ranking is not None:
        rankings.append(dense_ranking[:candidate_k])
    elif query_embedding is not None and index.embeddings is not None:
        rankings.append(_rank(index.dense(query_embedding), candidate_k))
    fused = rrf_fuse([r for r in rankings if r])[:candidate_k]
    hits = [Hit(i, s) for i, s in fused]
    if reranker and hits:
        scores = reranker.score_pairs([(query, index.texts[h.index]) for h in hits])
        if scores:
            for h, sc in zip(hits, scores):
                h.rerank = float(sc)
            hits.sort(key=lambda h: h.rerank or 0.0, reverse=True)
            if min_rerank is not None:
                hits = [h for h in hits if (h.rerank or 0.0) >= min_rerank]
    return hits[:top_k]
