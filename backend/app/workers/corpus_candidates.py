from __future__ import annotations

LEXICAL_CANDIDATE_DOCS = 300


def top_candidates(scores: dict[str, float], limit: int = LEXICAL_CANDIDATE_DOCS) -> set[str]:
    """Mengambil `limit` dokumen dengan skor kelangkaan tertinggi."""
    ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
    return {doc_id for doc_id, _ in ranked[:limit]}


def pick_candidate_docs(hash_docs: dict[int, set[str]], limit: int = LEXICAL_CANDIDATE_DOCS) -> set[str]:
    """Memilih dokumen korpus kandidat sumber salinan, diberi bobot kelangkaan sidik jari.

    Sidik jari 5 huruf sangat umum: hampir semua dokumen berbagi sebagian besar. Karena itu setiap dokumen diberi skor
    jumlah 1/df (df = banyaknya dokumen yang memuat sidik jari itu), sehingga sumber salinan yang berbagi banyak
    sidik jari langka naik ke atas, sedangkan dokumen yang hanya berbagi potongan umum tersingkir.
    """
    scores: dict[str, float] = {}
    for docs in hash_docs.values():
        weight = 1.0 / len(docs)
        for doc_id in docs:
            scores[doc_id] = scores.get(doc_id, 0.0) + weight
    return top_candidates(scores, limit)
