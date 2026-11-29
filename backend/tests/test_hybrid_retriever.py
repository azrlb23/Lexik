from types import SimpleNamespace
from unittest.mock import patch

from app.engine.hybrid_retriever import SentenceIndex, contextualize_query, light_stem, retrieve, rrf_fuse, tokenize

TEXTS = [
    "Sistem menyimpan naskah pengguna secara terenkripsi di server.",
    "Pengujian kinerja dilakukan dengan 500 pengguna serentak.",
    "Admin hanya dapat memantau statistik tanpa mengubah data.",
    "Pembayaran token memakai Midtrans Snap dengan webhook bertanda tangan.",
]


def test_light_stem_and_tokenize_drop_stopwords_and_affixes():
    assert light_stem("pengujian") == light_stem("menguji") == light_stem("diuji") == "uji"
    toks = tokenize("Pengujian yang dilakukan oleh sistem")
    assert "yang" not in toks and "oleh" not in toks


def test_bm25_ranks_the_matching_sentence_first():
    index = SentenceIndex(TEXTS)
    scores = index.bm25("bagaimana pembayaran token dilakukan")
    assert max(range(len(TEXTS)), key=lambda i: scores[i]) == 3


def test_rrf_rewards_agreement_between_rankings():
    fused = dict(rrf_fuse([[2, 0, 1], [2, 1, 0]]))
    assert max(fused, key=fused.get) == 2


def test_contextualize_query_merges_previous_question_for_followups():
    history = [("USER", "Bagaimana sistem pembayaran token bekerja?"), ("ASSISTANT", "Memakai Midtrans.")]
    assert "pembayaran" in contextualize_query("kenapa itu aman?", history)
    long_q = "Jelaskan secara rinci bagaimana admin memantau statistik pengguna setiap hari"
    assert contextualize_query(long_q, history) == long_q
    assert contextualize_query("kenapa?", None) == "kenapa?"


def test_retrieve_uses_dense_ranking_and_reranker_threshold():
    index = SentenceIndex(TEXTS)
    hits = retrieve(index, "statistik admin", None, top_k=2, dense_ranking=[2, 0])
    assert hits[0].index == 2
    reranker = SimpleNamespace(score_pairs=lambda pairs: [0.9 if "Admin" in t else 0.01 for _, t in pairs])
    hits = retrieve(index, "statistik admin", None, top_k=3, dense_ranking=[0, 2, 1], reranker=reranker, min_rerank=0.5)
    assert [h.index for h in hits] == [2]


def test_rank_in_memory_caches_the_index(monkeypatch):
    from app.services import chat_retrieval as cr

    calls = []

    def fake_embed(texts):
        calls.append(len(texts))
        return [[1.0, 0.0] if "Admin" in t else [0.0, 1.0] for t in texts]

    cr._cache.clear()
    monkeypatch.setattr(cr, "embed_texts", fake_embed)
    monkeypatch.setattr(cr, "USE_RERANKER", False)
    first = cr.rank_in_memory("doc-1", TEXTS, "admin statistik", [1.0, 0.0], 1)
    second = cr.rank_in_memory("doc-1", TEXTS, "admin statistik", [1.0, 0.0], 1)
    assert first == second == [2] and calls == [len(TEXTS)]
