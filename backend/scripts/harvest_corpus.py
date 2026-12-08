from __future__ import annotations

import argparse
import hashlib
import sys
import time
import uuid
from functools import partial
from pathlib import Path

import httpx
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import settings
from app.engine.preprocessor import TextPreprocessor
from app.engine.tier1_lexical import WinnowingLexicalEngine
from app.engine.tier2_semantic import SemanticEngine
from app.models.corpus import CorpusDocument, DocumentChunk, LexicalFingerprint
from scripts.harvest_sources import fetch_arxiv_batch, fetch_doaj_batch, fetch_openalex_sliced
from scripts.harvest_sources_extra import (
    ARXIV_CATEGORIES, CROSSREF_QUERIES, DOAJ_QUERIES, EPMC_QUERIES, ID_ACADEMIC_QUERIES,
    OAI_ENDPOINTS, WIKI_EN_QUERIES, WIKI_ID_QUERIES, fetch_crossref_batch,
    fetch_europe_pmc_batch, fetch_oai_pmh_batch, fetch_wikipedia_batch,
)

USER_AGENT = "VeriTextAI/1.0 (mailto:admin@veritext.ai)"


def flush_pending(session, lexical: WinnowingLexicalEngine, semantic: SemanticEngine, pending: list) -> int:
    if not pending:
        return 0
    all_sents = [s.text for _, _, sents in pending for s in sents]
    embs = semantic.embed_sentences(all_sents)
    emb_idx = 0
    for doc_row, abstract, sents in pending:
        session.add(doc_row)
        for idx, sent in enumerate(sents):
            session.add(DocumentChunk(corpus_doc_id=doc_row.id, chunk_index=idx, chunk_text=sent.text, embedding=embs[emb_idx]))
            emb_idx += 1
        for h_val, pos in lexical.extract_fingerprints(abstract):
            session.add(LexicalFingerprint(corpus_doc_id=doc_row.id, fingerprint_hash=h_val, position_start=pos))
    session.commit()
    count = len(pending)
    pending.clear()
    return count


def queue_items(items: list[dict[str, str]], seen_hashes: set[str], pending: list, remaining_cap: int) -> None:
    for item in items:
        if remaining_cap <= 0:
            break
        title, abstract = item.get("title", "").strip()[:500], item.get("abstract", "").strip()
        if len(title) < 8 or len(abstract.split()) < 35:
            continue
        sha = hashlib.sha256(f"{title}\n{abstract}".encode()).hexdigest()
        if sha in seen_hashes:
            continue
        sents = [s for s in TextPreprocessor.segment_sentences(abstract) if s.word_count >= 5]
        if not sents:
            continue
        seen_hashes.add(sha)
        doc_id = uuid.uuid4()
        pending.append((CorpusDocument(
            id=doc_id, title=title, category=(item.get("category") or "Academic")[:255],
            academic_year=(item.get("year") or "")[:20],
            stored_filename=f"{item['source_key']}_{str(doc_id)[:8]}"[:500],
            sha256_hash=sha, status="INDEXED", total_chunks=len(sents),
        ), abstract, sents))
        remaining_cap -= 1


def harvest_groups(session, lexical, semantic, seen_hashes: set[str], groups, quota: int, tag: str) -> int:
    added, pending = 0, []
    for calls in groups:
        for label, fetch_fn in calls:
            if added + len(pending) >= quota:
                break
            try:
                items = fetch_fn()
            except Exception as err:  # noqa: BLE001
                print(f"[{tag}] {label} skipped: {err}", flush=True)
                time.sleep(0.2)
                continue
            if not items:
                break
            queue_items(items, seen_hashes, pending, quota - added - len(pending))
            if len(pending) >= 150:
                added += flush_pending(session, lexical, semantic, pending)
                print(f"[{tag}] {label} harvested={added}/{quota}", flush=True)
            time.sleep(0.2)
        if added + len(pending) >= quota:
            break
    added += flush_pending(session, lexical, semantic, pending)
    print(f"[{tag}] finished harvested={added}/{quota}", flush=True)
    return added


def main() -> None:
    parser = argparse.ArgumentParser(description="Harvest multi-source open-access academic corpus into pgvector")
    parser.add_argument("--target", type=int, default=15000, help="Total new documents to harvest in this run")
    parser.add_argument("--source", choices=["all", "id-only", "openalex", "doaj", "arxiv", "crossref", "wikipedia", "oai", "epmc"], default="all")
    parser.add_argument("--years", default="2025,2024,2023,2022,2021,2020,2019,2018,2017,2016,2015", help="Comma-separated OpenAlex years")
    args = parser.parse_args()
    years = [y.strip() for y in args.years.split(",") if y.strip()]

    Session = sessionmaker(bind=create_engine(settings.DATABASE_URL.replace("+asyncpg", "")))
    lexical, semantic = WinnowingLexicalEngine(), SemanticEngine()

    with Session() as session, httpx.Client(timeout=30.0, follow_redirects=True, headers={"User-Agent": USER_AGENT}) as client:
        seen_hashes = set(session.execute(text("SELECT sha256_hash FROM corpus_documents")).scalars().all())
        print(f"Existing corpus_documents={len(seen_hashes)}, target_new={args.target}, source={args.source}", flush=True)
        added = 0
        slot = max(1, args.target // 8) if args.source == "all" else args.target
        def run(tag: str, groups: list, quota: int) -> int:
            rem = min(quota, args.target - added)
            return harvest_groups(session, lexical, semantic, seen_hashes, groups, rem, tag) if rem > 0 else 0
        if args.source == "id-only":
            added += run("WIKI-ID", [[(f"id:{q}", partial(fetch_wikipedia_batch, client, "id", q))] for q in WIKI_ID_QUERIES], min(1000, args.target // 20))
            added += run("DOAJ-ID", [[(f"q={q} p={p}", partial(fetch_doaj_batch, client, q, p)) for p in range(1, 16)] for q in ID_ACADEMIC_QUERIES], args.target // 5)
            added += run("CROSSREF-ID", [[(f"q={q} o={o}", partial(fetch_crossref_batch, client, q, o)) for o in range(0, 601, 100)] for q in ID_ACADEMIC_QUERIES], args.target // 5)
            added += run("OA-ID", [[(f"y={y} p={p}", partial(fetch_openalex_sliced, client, "id", y, p)) for p in range(1, 51)] for y in years], args.target - added)
        if args.source in ("all", "openalex"):
            q_id = max(slot, args.target // 4) if args.source == "all" else max(1, args.target // 2)
            added += run("OA-ID", [[(f"y={y} p={p}", partial(fetch_openalex_sliced, client, "id", y, p)) for p in range(1, 51)] for y in years], q_id)
        if args.source in ("all", "doaj"):
            added += run("DOAJ", [[(f"q={q} p={p}", partial(fetch_doaj_batch, client, q, p)) for p in range(1, 26)] for q in DOAJ_QUERIES], slot)
        if args.source in ("all", "arxiv"):
            added += run("ARXIV", [[(f"cat={c} s={s}", partial(fetch_arxiv_batch, client, c, s)) for s in range(0, 2000, 200)] for c in ARXIV_CATEGORIES], slot)
        if args.source in ("all", "crossref"):
            added += run("CROSSREF", [[(f"q={q} o={o}", partial(fetch_crossref_batch, client, q, o)) for o in range(0, 1000, 100)] for q in CROSSREF_QUERIES], slot)
        if args.source in ("all", "wikipedia"):
            added += (w_id := run("WIKI-ID", [[(f"id:{q}", partial(fetch_wikipedia_batch, client, "id", q))] for q in WIKI_ID_QUERIES], max(1, slot // 2)))
            added += run("WIKI-EN", [[(f"en:{q}", partial(fetch_wikipedia_batch, client, "en", q))] for q in WIKI_EN_QUERIES], max(1, slot - w_id))
        if args.source in ("all", "oai"):
            added += run("OAI", [[(tag, partial(fetch_oai_pmh_batch, client, url, tag))] for tag, url in OAI_ENDPOINTS], slot)
        if args.source in ("all", "epmc"):
            added += run("EPMC", [[(f"epmc:{q}", partial(fetch_europe_pmc_batch, client, q))] for q in EPMC_QUERIES], slot)
        if args.source in ("all", "openalex") and added < args.target:
            added += run("OA-EN", [[(f"y={y} p={p}", partial(fetch_openalex_sliced, client, "en", y, p)) for p in range(1, 51)] for y in years], args.target - added)
        total = session.execute(text("SELECT count(*) FROM corpus_documents")).scalar()
        print(f"DONE added_new={added} total_corpus_documents={total}", flush=True)


if __name__ == "__main__":
    main()
