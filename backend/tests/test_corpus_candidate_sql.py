from __future__ import annotations

import random
import uuid

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models.corpus import CorpusDocument, LexicalFingerprint
from app.workers import corpus_candidate_sql as cs
from app.workers.corpus_candidates import pick_candidate_docs


@pytest.fixture()
def db():
    engine = create_engine("sqlite:///:memory:")
    CorpusDocument.__table__.create(engine)
    LexicalFingerprint.__table__.create(engine)
    session = sessionmaker(bind=engine)()
    rng = random.Random(7)
    docs = []
    for i in range(30):
        status = "INDEXED" if i % 6 else "PENDING_INDEX"
        docs.append(CorpusDocument(id=uuid.uuid4(), title=f"Dokumen {i}", category="General",
                                   stored_filename=f"f{i}.txt", sha256_hash="0" * 64, status=status))
    session.add_all(docs)
    session.flush()
    for d in docs:
        for h in rng.sample(range(1, 60), rng.randint(5, 30)):
            for pos in range(rng.randint(1, 3)):
                session.add(LexicalFingerprint(corpus_doc_id=d.id, fingerprint_hash=h, position_start=pos * 10))
    session.commit()
    yield session, docs
    session.close()


def _old_scores(session, hashes):
    rows = session.query(LexicalFingerprint.fingerprint_hash, LexicalFingerprint.corpus_doc_id) \
        .join(CorpusDocument, LexicalFingerprint.corpus_doc_id == CorpusDocument.id) \
        .filter(CorpusDocument.status == "INDEXED", LexicalFingerprint.fingerprint_hash.in_(hashes)).all()
    hash_docs: dict[int, set[str]] = {}
    for h, d in rows:
        hash_docs.setdefault(h, set()).add(str(d))
    return hash_docs


@pytest.mark.parametrize("batch", [5000, 4, 1])
def test_sql_scores_match_python_rarity_scores(db, monkeypatch, batch):
    session, _ = db
    monkeypatch.setattr(cs, "HASH_BATCH", batch)
    hashes = list(range(5, 45))
    hash_docs = _old_scores(session, hashes)
    expected: dict[str, float] = {}
    for docs in hash_docs.values():
        for d in docs:
            expected[d] = expected.get(d, 0.0) + 1.0 / len(docs)
    got = cs.score_docs(session, hashes)
    assert got.keys() == expected.keys()
    for key, value in expected.items():
        assert got[key] == pytest.approx(value)


@pytest.mark.parametrize("limit", [1, 5, 300])
def test_selected_candidates_equal_the_old_selection(db, limit):
    session, _ = db
    hashes = list(range(1, 60))
    scores = cs.score_docs(session, hashes)
    ranked = sorted(scores.values(), reverse=True)
    if limit < len(ranked) and ranked[limit - 1] == ranked[limit]:
        pytest.skip("skor sama di batas: urutan seri tidak terdefinisi")
    assert cs.score_candidate_docs(session, hashes, limit) == pick_candidate_docs(_old_scores(session, hashes), limit)


def test_unindexed_documents_are_never_candidates(db):
    session, docs = db
    skipped = {str(d.id) for d in docs if d.status != "INDEXED"}
    assert skipped and not (set(cs.score_docs(session, list(range(1, 60)))) & skipped)


def test_candidate_rows_cover_only_selected_docs_and_hashes(db):
    session, docs = db
    keep = [d.id for d in docs if d.status == "INDEXED"][:3]
    rows = cs.fetch_candidate_rows(session, [3, 4, 5, 6], keep)
    assert rows and {r[1] for r in rows} <= set(keep) and {r[0] for r in rows} <= {3, 4, 5, 6}
    assert cs.fetch_candidate_rows(session, [3], []) == []
