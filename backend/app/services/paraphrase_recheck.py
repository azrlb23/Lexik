from __future__ import annotations

import logging
from dataclasses import dataclass

from app.core.database import SyncSessionLocal
from app.engine.preprocessor import TextPreprocessor
from app.engine.reference_corpus import ReferenceCorpusBank
from app.engine.tier1_lexical import WinnowingLexicalEngine
from app.workers.task_helpers import load_corpus_indexes

logger = logging.getLogger(__name__)

RECHECK_FULL = "FULL"
RECHECK_LOCAL = "LOCAL"


@dataclass
class RecheckResult:
    passed: bool
    level: str
    reason: str | None = None


def recheck_replacement(text: str) -> RecheckResult:
    """Menjalankan ulang pemeriksaan lokal cepat terhadap basis korpus pembanding."""
    clean = (text or "").strip()[:3000]
    sentences = TextPreprocessor().segment_sentences(clean)
    if not sentences:
        return RecheckResult(True, RECHECK_LOCAL)
    bank = ReferenceCorpusBank.get_instance()
    try:
        with SyncSessionLocal() as db:
            index, _ = load_corpus_indexes(db, bank, logger, doc_text=text)
    except Exception as err:  # noqa: BLE001
        logger.warning("Periksa ulang memakai pembanding bawaan saja: %s", err)
        index = dict(bank.get_fingerprint_index())

    lexical = WinnowingLexicalEngine().analyze_document(text, sentences, index)
    if lexical.sentence_matches:
        title = lexical.sentence_matches[0].matched_source_title or "sumber pembanding"
        return RecheckResult(
            False,
            RECHECK_LOCAL,
            f"Teks pengganti masih cocok dengan {title}. Tulis ulang dengan susunan kalimat berbeda.",
        )
    return RecheckResult(True, RECHECK_LOCAL)
