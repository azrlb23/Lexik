from __future__ import annotations

import json
import logging
from typing import Any

from fastapi import HTTPException

from app.llm.gateway import DualEngineLLMGateway
from app.models.audit import AuditReport, AuditSentence
from app.models.user import User
from app.models.wallet import TokenWallet
from app.services import ai_quota
from app.services.chat_guardrail import enforce_academic_guardrail
from app.services.paraphrase_helper import apply_paraphrase_update
from app.services.paraphrase_prompt import build_paraphrase_prompt, score_paraphrase_variations

logger = logging.getLogger(__name__)
AI_UNAVAILABLE = "AI_001: Layanan AI sedang tidak tersedia. Kuota Anda tidak dipotong, coba lagi beberapa saat lagi."


def _try_local_paraphrase(original_text: str) -> tuple[list[dict[str, Any]], str]:
    try:
        from app.llm.local_paraphraser import generate_local_paraphrases

        local_vars = generate_local_paraphrases(original_text, count=3)
        if isinstance(local_vars, list) and local_vars:
            return local_vars[:3], "Transformers (Local)"
    except (ImportError, RuntimeError, OSError, ValueError, TypeError) as err:
        logger.debug("Local paraphraser fallback unavailable: %s", err)
    return [], ""


class AssistantService:
    @classmethod
    def check_academic_guardrail(cls, prompt: str) -> None:
        enforce_academic_guardrail(prompt)

    @classmethod
    def check_ai_quota_available(cls, user: User, wallet: TokenWallet | None, mode: str = "CHAT") -> None:
        ai_quota.check_available(user, wallet, mode)

    @classmethod
    def consume_ai_quota(cls, user: User, wallet: TokenWallet, mode: str = "CHAT") -> tuple[int, int, int, bool]:
        return ai_quota.consume(user, wallet, mode)

    @classmethod
    def generate_paraphrase_variations(
        cls, original_text: str, mode: str = "SENTENCE",
        gateway: DualEngineLLMGateway | None = None, preferred_engine: str = "auto", source_texts: list[str] | None = None,
    ) -> tuple[list[dict[str, Any]], str]:
        pref = (preferred_engine or "").strip().lower()
        if pref == "transformers":
            variations, active_engine = _try_local_paraphrase(original_text)
            if not variations:
                raise HTTPException(status_code=503, detail=AI_UNAVAILABLE)
            return score_paraphrase_variations(original_text, variations, source_texts), active_engine
        gw = gateway or DualEngineLLMGateway()
        effective_engine = (
            "nemotron" if pref in ("", "auto") and getattr(gw, "nemotron", None) is not None else preferred_engine
        )
        prompt = build_paraphrase_prompt(original_text, mode, source_texts)
        variations: list[dict[str, Any]] = []
        active_engine = "Synthesis Engine"
        try:
            raw_text, engine_name = gw.generate_text_with_failover(prompt, preferred_engine=effective_engine)
            if raw_text and engine_name:
                active_engine = engine_name
                cleaned = raw_text.strip()
                if cleaned.startswith("```"):
                    cleaned = cleaned.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
                start_i, end_i = cleaned.find("["), cleaned.rfind("]")
                if start_i != -1 and end_i > start_i:
                    cleaned = cleaned[start_i : end_i + 1]
                parsed = json.loads(cleaned)
                if isinstance(parsed, list) and len(parsed) >= 3:
                    variations = parsed[:3]
        except (json.JSONDecodeError, KeyError, TypeError, ValueError, RuntimeError, OSError, TimeoutError, ConnectionError) as err:
            logger.debug("Gateway paraphrase parsing fallback: %s", err)

        if not variations:
            variations, local_engine = _try_local_paraphrase(original_text)
            if local_engine:
                active_engine = local_engine

        if not variations:
            raise HTTPException(status_code=503, detail=AI_UNAVAILABLE)
        return score_paraphrase_variations(original_text, variations, source_texts), active_engine

    @classmethod
    def apply_paraphrase_in_place(
        cls, sentence: AuditSentence, selected_text: str,
        all_sentences: list[AuditSentence], report: AuditReport | None = None,
        mode: str = "SENTENCE", recheck_level: str | None = None,
    ) -> dict[str, Any]:
        return apply_paraphrase_update(sentence, selected_text, all_sentences, report, mode=mode, recheck_level=recheck_level)
