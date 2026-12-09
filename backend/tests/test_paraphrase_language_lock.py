from __future__ import annotations

import json
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException

from app.services.assistant_service import AssistantService
from app.services.paraphrase_prompt import build_paraphrase_prompt

ENGLISH = "Therefore, it is important to study the dynamic behavior of Generation Z, including the buying decision-making process influenced by cafe atmosphere."
INDO_SOURCE = "Oleh karena itu, penting untuk mempelajari perilaku generasi Z yang bersifat dinamis termasuk proses pengambilan keputusan pembelian."
EN_OUT = [
    {"option_id": i, "style": "Formal", "text": t}
    for i, t in enumerate(
        [
            "Consequently, examining how Generation Z behaves is essential, particularly when cafe ambience shapes their purchases.",
            "For this reason, researchers should look into the purchasing choices of Generation Z that cafe atmosphere influences.",
            "A study of how young consumers decide to buy, shaped by the setting of a cafe, is therefore warranted.",
        ],
        start=1,
    )
]
ID_OUT = [
    {"option_id": i, "style": "Formal", "text": t}
    for i, t in enumerate(
        [
            "Sebagai contoh, penelitian terhadap dinamika perilaku Generasi Z dalam proses pembelian merupakan hal yang krusial.",
            "Oleh karena itu, perlu adanya kajian mengenai dinamika perilaku Generasi Z yang mencakup keputusan pembelian.",
            "Studi terhadap pola pembelian Generasi Z yang diinfleksikan oleh lingkungan kafe dianggap penting untuk dilakukan.",
        ],
        start=1,
    )
]


def _gateway(*answers: list[dict]) -> MagicMock:
    gw = MagicMock()
    gw.nemotron = None
    gw.generate_text_with_failover.side_effect = [(json.dumps(a), "Gemini (test)") for a in answers]
    return gw


def test_english_prompt_demands_english_even_with_indonesian_source() -> None:
    prompt = build_paraphrase_prompt(ENGLISH, "SENTENCE", [INDO_SOURCE])
    assert "BAHASA TEKS ASLI: Inggris" in prompt
    assert "DILARANG menulis atau menerjemahkan ke bahasa Indonesia" in prompt
    assert "jangan meniru bahasanya" in prompt


def test_english_text_gets_english_variations() -> None:
    variations, _ = AssistantService.generate_paraphrase_variations(ENGLISH, gateway=_gateway(EN_OUT))
    assert len(variations) == 3 and variations[0]["text"].startswith("Consequently")


def test_wrong_language_answer_is_retried_with_a_warning() -> None:
    gw = _gateway(ID_OUT, EN_OUT)
    variations, _ = AssistantService.generate_paraphrase_variations(ENGLISH, gateway=gw, source_texts=[INDO_SOURCE])
    assert len(variations) == 3 and variations[0]["text"].startswith("Consequently")
    assert gw.generate_text_with_failover.call_count == 2
    assert "jawaban sebelumnya salah bahasa" in gw.generate_text_with_failover.call_args_list[1].args[0]


def test_english_never_falls_back_to_indonesian_only_local_model(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.services import assistant_service as svc

    called = []
    monkeypatch.setattr(svc, "_try_local_paraphrase", lambda t: called.append(t) or (ID_OUT, "Transformers (Local)"))
    with pytest.raises(HTTPException) as err:
        AssistantService.generate_paraphrase_variations(ENGLISH, gateway=_gateway(ID_OUT, ID_OUT))
    assert err.value.status_code == 503 and not called


def test_indonesian_text_still_uses_local_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.services import assistant_service as svc

    monkeypatch.setattr(svc, "_try_local_paraphrase", lambda t: (ID_OUT, "Transformers (Local)"))
    gw = MagicMock()
    gw.nemotron = None
    gw.generate_text_with_failover.return_value = ("", "")
    variations, engine = AssistantService.generate_paraphrase_variations(INDO_SOURCE, gateway=gw)
    assert len(variations) == 3 and engine == "Transformers (Local)"
