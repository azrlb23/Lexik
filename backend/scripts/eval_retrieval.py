"""Mengukur akurasi pencarian kutipan Asisten AI pada naskah milik satu akun uji (data tidak diekspor).

Contoh: PYTHONPATH=. ./venv/bin/python scripts/eval_retrieval.py --email akun@mail.com --per-doc 12 --cache /tmp/q.json
Pertanyaan dibuat LLM dari kalimat emas (dengan kata-kata berbeda), lalu tiap metode diukur: hit@1, hit@3, hit@8, MRR, dan waktu.
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import random
import time

from sqlalchemy import create_engine, text

from app.core.config import settings
from app.engine.hybrid_retriever import SentenceIndex, retrieve
from app.engine.tier2_reranker import SemanticReranker
from app.engine.tier2_semantic import SemanticEngine
from app.llm.gateway import DualEngineLLMGateway

PROMPT = ("Tulis satu pertanyaan singkat dalam bahasa Indonesia yang jawabannya ada pada kalimat berikut. "
          "Gunakan kata-kata sendiri, jangan menyalin frasa dari kalimat. Keluarkan hanya pertanyaannya.\n\nKalimat: ")


def load_docs(email: str, per_doc: int, seed: int) -> list[dict]:
    rng = random.Random(seed)
    docs = []
    with create_engine(settings.SYNC_DATABASE_URL).connect() as c:
        tasks = c.execute(text("""select distinct on (t.document_id) t.id, d.original_filename from audit_tasks t
            join documents d on d.id = t.document_id join users u on u.id = t.user_id
            where u.email = :e and t.status = 'SUCCESS' order by t.document_id, t.created_at desc"""), {"e": email}).fetchall()
        for tid, name in tasks:
            rows = c.execute(text("select sentence_text from audit_sentences where audit_task_id=:t and is_citation=false order by sentence_index"), {"t": tid}).fetchall()
            texts = [r[0] for r in rows if len(r[0].split()) >= 3]
            gold = [i for i, t in enumerate(texts) if len(t.split()) >= 14]
            if len(gold) >= 5:
                docs.append({"name": name, "texts": texts, "gold": sorted(rng.sample(gold, min(per_doc, len(gold))))})
    return docs


def make_queries(docs: list[dict], cache: str, engine: str = "auto") -> dict[str, str]:
    store = json.load(open(cache)) if cache and os.path.exists(cache) else {}
    gw = DualEngineLLMGateway()
    for d in docs:
        for i in d["gold"]:
            key = f"{d['name']}#{i}"
            if key not in store:
                out, _ = gw.generate_text_with_failover(PROMPT + d["texts"][i], engine)
                if out:
                    store[key] = out.strip().splitlines()[0].strip("\"' ")
                    if cache:  # simpan bertahap agar putaran berikutnya tidak membuat ulang pertanyaan
                        json.dump(store, open(cache, "w"))
                    print(f"PROG pertanyaan={len(store)}", flush=True)
    return store


def evaluate(docs: list[dict], queries: dict[str, str]) -> None:
    sem, methods = SemanticEngine(), {"dense": 0, "bm25": 1, "hibrida": 2, "hibrida+rerank": 3}
    res = {m: {"hits": [], "ms": 0.0} for m in methods}
    for d in docs:
        index = SentenceIndex(d["texts"], sem.embed_sentences(d["texts"]))
        for i in d["gold"]:
            q = queries.get(f"{d['name']}#{i}")
            if not q:
                continue
            qe = sem.embed_sentence(q)
            for name in methods:
                t0 = time.time()
                if name == "dense":
                    sc = index.dense(qe)
                    order = sorted(range(len(sc)), key=lambda j: sc[j], reverse=True)[:8]
                elif name == "bm25":
                    sc = index.bm25(q)
                    order = [j for j in sorted(range(len(sc)), key=lambda j: sc[j], reverse=True)[:8] if sc[j] > 0]
                else:
                    order = [h.index for h in retrieve(index, q, qe, 8, reranker=SemanticReranker if name.endswith("rerank") else None)]
                res[name]["ms"] += (time.time() - t0) * 1000
                res[name]["hits"].append(order.index(i) + 1 if i in order else 0)
    n = len(res["dense"]["hits"])
    print(f"RES pertanyaan={n} dokumen={len(docs)} kalimat/dokumen~{sum(len(d['texts']) for d in docs) // max(1, len(docs))}")
    for name, r in res.items():
        h = r["hits"]
        mrr = sum(1 / x for x in h if x) / max(1, n)
        print(f"RES {name:15s} hit@1={sum(1 for x in h if 1 <= x <= 1) / n:.0%} hit@3={sum(1 for x in h if 1 <= x <= 3) / n:.0%} hit@8={sum(1 for x in h if x) / n:.0%} MRR={mrr:.2f} waktu={r['ms'] / n:.0f}ms")


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    ap = argparse.ArgumentParser()
    ap.add_argument("--email", required=True)
    ap.add_argument("--per-doc", type=int, default=12)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--cache", default="")
    ap.add_argument("--engine", default="auto", help="mesin pembuat pertanyaan: auto, gemini, ollama, deepseek")
    a = ap.parse_args()
    documents = load_docs(a.email, a.per_doc, a.seed)
    evaluate(documents, make_queries(documents, a.cache, a.engine))
