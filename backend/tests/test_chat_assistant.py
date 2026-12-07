import json
import uuid
from unittest.mock import MagicMock, patch

import pytest
from fastapi import HTTPException

from app.llm.gateway import DualEngineLLMGateway
from app.models.audit import AuditReport, AuditSentence
from app.models.user import User
from app.models.wallet import TokenWallet
from app.services.assistant_service import AssistantService


def test_academic_guardrail():
    AssistantService.check_academic_guardrail("Bantu saya memparafrasekan hipotesis ini.")
    with pytest.raises(HTTPException) as exc_empty:
        AssistantService.check_academic_guardrail("   ")
    assert exc_empty.value.status_code == 400
    assert "CHAT_001" in exc_empty.value.detail

    with pytest.raises(HTTPException) as exc_pat:
        AssistantService.check_academic_guardrail("Tolong buatkan skripsi penuh bab 1 sampai 5.")
    assert exc_pat.value.status_code == 400
    assert "CHAT_001" in exc_pat.value.detail

    with pytest.raises(HTTPException) as exc_joki:
        AssistantService.check_academic_guardrail("Tolong buatkan makalah tentang AI untuk besok.")
    assert exc_joki.value.status_code == 400
    assert "CHAT_001" in exc_joki.value.detail


def test_consume_quota_free_trial():
    user = User(role="FREE")
    wallet = TokenWallet(balance=5, ai_trial_remaining=3, ai_chat_allowance_remaining=0)
    for expected_trial in (2, 1, 0):
        trial, bal, allow, deducted = AssistantService.consume_ai_quota(user, wallet)
        assert trial == expected_trial
        assert bal == 5
        assert allow == 0
        assert deducted is False

    with pytest.raises(HTTPException) as exc:
        AssistantService.consume_ai_quota(user, wallet)
    assert exc.value.status_code == 402
    assert "CHAT_002" in exc.value.detail


def test_consume_quota_premium_allowance_and_rejects_full_page():
    user = User(role="PREMIUM")
    wallet = TokenWallet(balance=1, ai_trial_remaining=0, ai_chat_allowance_remaining=0)
    assert AssistantService.consume_ai_quota(user, wallet, mode="SENTENCE") == (0, 0, 9, True)
    assert AssistantService.consume_ai_quota(user, wallet, mode="PARAGRAPH") == (0, 0, 8, False)
    for idx in range(8):
        expected_allow = 7 - idx
        mode = "SENTENCE" if idx % 2 == 0 else "PARAGRAPH"
        assert AssistantService.consume_ai_quota(user, wallet, mode=mode) == (0, 0, expected_allow, False)

    with pytest.raises(HTTPException) as exc:
        AssistantService.consume_ai_quota(user, wallet, mode="SENTENCE")
    assert exc.value.status_code == 402
    assert "AUDIT_001" in exc.value.detail

    with pytest.raises(HTTPException) as exc_fp:
        AssistantService.consume_ai_quota(user, wallet, mode="FULL_PAGE")
    assert exc_fp.value.status_code == 422
    assert "INVALID_PARAPHRASE_MODE" in exc_fp.value.detail


def test_paraphrase_without_ai_engine_returns_503_not_fake_variations():
    mock_gw = MagicMock()
    mock_gw.generate_text_with_failover.return_value = (None, "")
    with (
        patch("app.llm.local_paraphraser.generate_local_paraphrases", return_value=[]),
        pytest.raises(HTTPException) as exc,
    ):
        AssistantService.generate_paraphrase_variations("Model ini meningkatkan akurasi.", gateway=mock_gw)
    assert exc.value.status_code == 503
    assert "AI_001" in exc.value.detail


def test_generate_paraphrase_variations_gateway():
    mock_gw = MagicMock()
    json_payload = json.dumps([
        {"option_id": 1, "style": "Formal", "text": "Hasil kajian menunjukkan relevansi tinggi.", "predicted_score": 7.5},
        {"option_id": 2, "style": "Ringkas & Padat", "text": "Kajian ini sangat relevan.", "predicted_score": 6.0},
        {"option_id": 3, "style": "Analitis Ekspansif", "text": "Secara holistik telaah ini berkontribusi luas.", "predicted_score": 8.0},
    ])
    mock_gw.generate_text_with_failover.return_value = (json_payload, "Gemini (gemini-2.5-flash)")
    vars_, engine = AssistantService.generate_paraphrase_variations("Teks uji.", gateway=mock_gw)
    assert len(vars_) == 3
    assert engine == "Gemini (gemini-2.5-flash)"
    assert vars_[0]["predicted_score"] == 0.0


def test_apply_paraphrase_in_place():
    s1 = AuditSentence(id=uuid.uuid4(), sentence_text="Old text", current_text="Old text", similarity_score=85.0, match_type="RED")
    s2 = AuditSentence(id=uuid.uuid4(), sentence_text="Second", current_text="Second", similarity_score=75.0, match_type="ORANGE")
    report = AuditReport(score_composite=80.0)

    res = AssistantService.apply_paraphrase_in_place(s1, "Kalimat hasil parafrase baru.", [s1, s2], report)
    assert s1.match_type == "RESOLVED_GREEN"
    assert s1.is_modified is True
    assert s1.similarity_score == 0.0
    assert s1.current_text == "Kalimat hasil parafrase baru."
    assert res["match_type"] == "RESOLVED_GREEN"
    assert res["new_similarity"] == 0.0
    assert res["new_composite_score"] == 37.5
    assert report.score_composite == 37.5


def test_gateway_preferred_engine_ollama_before_gemini():
    call_order: list[str] = []
    gemini = MagicMock(model="gemini-mock")
    gemini.generate_text.side_effect = lambda _p: call_order.append("gemini") or "Jawaban Gemini"
    deepseek = MagicMock(model="deepseek-mock")
    deepseek.generate_text.side_effect = lambda _p: call_order.append("deepseek") or None
    ollama = MagicMock(model="qwen2.5:7b")
    ollama.generate_text.side_effect = lambda _p: call_order.append("ollama") or None

    gw = DualEngineLLMGateway(gemini_client=gemini, deepseek_client=deepseek, ollama_client=ollama, strategy="gemini_first")
    text, engine = gw.generate_text_with_failover("Uji urutan engine", preferred_engine="ollama")
    assert text == "Jawaban Gemini"
    assert engine == "Gemini (gemini-mock)"
    assert call_order == ["ollama", "gemini"]


def test_generate_paraphrase_auto_prefers_nemotron_and_respects_explicit_engines():
    json_payload = json.dumps([
        {"option_id": 1, "style": "Formal", "text": "Kajian ini menguji metode baru.", "predicted_score": 5.0},
        {"option_id": 2, "style": "Ringkas & Padat", "text": "Riset ini menguji metode.", "predicted_score": 4.0},
        {"option_id": 3, "style": "Analitis Ekspansif", "text": "Studi ini mengevaluasi pendekatan baru.", "predicted_score": 6.0},
    ])
    calls: list[str] = []
    gemini = MagicMock(model="gemini-3.6-flash")
    gemini.generate_text.side_effect = lambda _p: calls.append("gemini") or json_payload
    deepseek = MagicMock(model="deepseek/deepseek-v4.1-flash", base_url="http://localhost:20128/v1")
    deepseek.generate_text.side_effect = lambda _p: calls.append("deepseek") or json_payload
    nemotron = MagicMock(model="nvidia/nemotron-3.5-lightning:free", base_url="https://openrouter.ai/api/v1")
    nemotron.generate_text.side_effect = lambda _p: calls.append("nemotron") or json_payload
    ollama = MagicMock(model="qwen2.5:7b")
    ollama.generate_text.side_effect = lambda _p: calls.append("ollama") or json_payload

    gw = DualEngineLLMGateway(
        gemini_client=gemini, deepseek_client=deepseek, nemotron_client=nemotron,
        ollama_client=ollama, strategy="gemini_first",
    )

    _, eng_auto = AssistantService.generate_paraphrase_variations("Teks uji.", gateway=gw, preferred_engine="auto")
    assert eng_auto.startswith("Nemotron")
    _, eng_empty = AssistantService.generate_paraphrase_variations("Teks uji.", gateway=gw, preferred_engine="")
    assert eng_empty.startswith("Nemotron")
    _, eng_gem = AssistantService.generate_paraphrase_variations("Teks uji.", gateway=gw, preferred_engine="gemini")
    assert eng_gem.startswith("Gemini")
    _, eng_oll = AssistantService.generate_paraphrase_variations("Teks uji.", gateway=gw, preferred_engine="ollama")
    assert eng_oll.startswith("Ollama")
    _, eng_ds = AssistantService.generate_paraphrase_variations("Teks uji.", gateway=gw, preferred_engine="deepseek")
    assert eng_ds.startswith("DeepSeek")
    assert calls == ["nemotron", "nemotron", "gemini", "ollama", "deepseek"]
