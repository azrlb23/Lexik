from __future__ import annotations

import logging
from dataclasses import dataclass

from app.core.database import SyncSessionLocal
from app.engine.preprocessor import TextPreprocessor
from app.engine.reference_corpus import ReferenceCorpusBank
from app.engine.tier1_lexical import WinnowingLexicalEngine
from app.engine.tier4_source_builder import scan_web_sources
from app.engine.web_scanner import GeminiWebScanner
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
    """Menjalankan ulang pemeriksaan sumber pada teks pengganti: pembanding internal lalu web.

    Level FULL berarti pemindaian web ikut berjalan; LOCAL berarti hanya pembanding internal yang diperiksa.
    """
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
        return RecheckResult(False, RECHECK_LOCAL, f"Teks pengganti masih cocok dengan {title}. Tulis ulang dengan susunan kalimat berbeda.")

    scanner = GeminiWebScanner(semantic_engine=bank.semantic_engine)
    matches, available, _note = scan_web_sources(scanner, sentences, None)
    if matches:
        host = matches[0].source_title or matches[0].source_url or "sumber di web"
        return RecheckResult(False, RECHECK_FULL, f"Teks pengganti masih cocok dengan {host}. Tulis ulang dengan susunan kalimat berbeda.")
    return RecheckResult(True, RECHECK_FULL if available else RECHECK_LOCAL)
