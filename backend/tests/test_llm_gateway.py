from __future__ import annotations

import unittest
from unittest.mock import MagicMock, patch

from app.engine.preprocessor import SentenceSpan
from app.llm.deepseek_client import DeepSeekRouterClient
from app.llm.gateway import DualEngineLLMGateway
from app.llm.gemini_client import GeminiFlashClient, clean_llm_json
from app.llm.ollama_client import OllamaLocalClient


class TestLLMGatewayAndClients(unittest.TestCase):
    def test_clean_llm_json(self):
        raw = "```json\n{\"ai_probability\": 75.0, \"suspicious_sentences\": [],}\n```"
        parsed = clean_llm_json(raw)
        self.assertEqual(parsed["ai_probability"], 75.0)

    def test_gemini_client_generate_json(self):
        client = GeminiFlashClient(api_key="mock-key", model="gemini-2.5-flash")
        mock_resp = MagicMock(status_code=200)
        mock_resp.json.return_value = {
            "candidates": [{"content": {"parts": [{"text": '{"ai_probability": 80.0}'}]}}]
        }
        with patch("httpx.Client.post", return_value=mock_resp):
            res = client.generate_json("test prompt")
        self.assertIsNotNone(res)
        self.assertEqual(res["ai_probability"], 80.0)

    def test_deepseek_client_generate_json(self):
        client = DeepSeekRouterClient(api_key="mock-key", model="deepseek-v4.1-flash")
        mock_resp = MagicMock(status_code=200)
        mock_resp.json.return_value = {
            "choices": [{"message": {"content": '{"ai_probability": 70.0}'}}]
        }
        with patch("httpx.Client.post", return_value=mock_resp):
            res = client.generate_json("test prompt")
        self.assertIsNotNone(res)
        self.assertEqual(res["ai_probability"], 70.0)

    def test_gateway_failover_gemini_to_deepseek(self):
        gemini = GeminiFlashClient(api_key="mock-key")
        deepseek = DeepSeekRouterClient(api_key="mock-key")
        gateway = DualEngineLLMGateway(gemini_client=gemini, deepseek_client=deepseek, strategy="gemini_first")

        with patch.object(gemini, "generate_json", return_value=None), \
             patch.object(deepseek, "generate_json", return_value={"ai_probability": 65.0, "suspicious_sentences": []}):
            sentences = [
                SentenceSpan(index=0, text="Kalimat pembuka yang cukup panjang.", start_char=0, end_char=35, word_count=5, is_citation=False)
            ]
            data, engine_name = gateway.evaluate_sentences(sentences)
            self.assertIsNotNone(data)
            self.assertEqual(data["ai_probability"], 65.0)
            self.assertIn("DeepSeek", engine_name)

    def test_gateway_generate_text_failover(self):
        gemini = GeminiFlashClient(api_key="mock-key")
        deepseek = DeepSeekRouterClient(api_key="mock-key")
        gateway = DualEngineLLMGateway(gemini_client=gemini, deepseek_client=deepseek, strategy="gemini_first")

        with patch.object(gemini, "generate_text", return_value=None), \
             patch.object(deepseek, "generate_text", return_value="Parafrase hasil DeepSeek"):
            text, engine = gateway.generate_text_with_failover("Parafrase kalimat ini")
            self.assertEqual(text, "Parafrase hasil DeepSeek")
            self.assertIn("DeepSeek", engine)

    def test_client_order_deduplicates_identical_openrouter_endpoint(self):
        gemini = GeminiFlashClient(api_key="mock-key", model="gemini-3.6-flash")
        deepseek = DeepSeekRouterClient(
            api_key="or-key", model="nvidia/nemotron-3.5-lightning:free", base_url="https://openrouter.ai/api/v1"
        )
        nemotron = DeepSeekRouterClient(
            api_key="or-key", model="nvidia/nemotron-3.5-lightning:free", base_url="https://openrouter.ai/api/v1"
        )
        ollama = OllamaLocalClient()
        gw = DualEngineLLMGateway(
            gemini_client=gemini, deepseek_client=deepseek, nemotron_client=nemotron,
            ollama_client=ollama, strategy="gemini_first",
        )
        for pref in (None, "gemini", "deepseek", "nemotron", "ollama"):
            order = gw._client_order(pref)
            clients = [c for c, _ in order]
            self.assertNotIn(deepseek, clients)
            self.assertEqual(clients.count(nemotron), 1)
        self.assertIs(gw._client_order("ollama")[0][0], ollama)
        self.assertIs(gw._client_order("gemini")[0][0], gemini)
        self.assertIs(gw._client_order("nemotron")[0][0], nemotron)

    def test_client_order_keeps_deepseek_when_router9_differs(self):
        gemini = GeminiFlashClient(api_key="mock-key", model="gemini-3.6-flash")
        deepseek = DeepSeekRouterClient(
            api_key="r9-key", model="deepseek/deepseek-v4.1-flash", base_url="http://localhost:20128/v1"
        )
        nemotron = DeepSeekRouterClient(
            api_key="or-key", model="nvidia/nemotron-3.5-lightning:free", base_url="https://openrouter.ai/api/v1"
        )
        gw = DualEngineLLMGateway(
            gemini_client=gemini, deepseek_client=deepseek, nemotron_client=nemotron, strategy="gemini_first"
        )
        clients = [c for c, _ in gw._client_order()]
        self.assertIn(deepseek, clients)
        self.assertIn(nemotron, clients)

    def test_gemini_generate_text_caps_request_timeout_at_12s(self):
        client = GeminiFlashClient(api_key="mock-key", model="gemini-3.6-flash", timeout_s=25)
        mock_resp = MagicMock(status_code=200)
        mock_resp.json.return_value = {"candidates": [{"content": {"parts": [{"text": "ok"}]}}]}
        with patch("app.llm.gemini_client.httpx.Client") as mock_http:
            mock_http.return_value.__enter__.return_value.post.return_value = mock_resp
            res = client.generate_text("uji cepat")
        self.assertEqual(res, "ok")
        self.assertEqual(mock_http.call_args.kwargs["timeout"], 12.0)

    def test_openrouter_generate_text_disables_reasoning_and_caps_timeout(self):
        client = DeepSeekRouterClient(
            api_key="or-key", model="nvidia/nemotron-3.5-lightning:free",
            base_url="https://openrouter.ai/api/v1", timeout_s=30,
        )
        mock_resp = MagicMock(status_code=200)
        mock_resp.json.return_value = {"choices": [{"message": {"content": "ok"}}]}
        with patch("app.llm.deepseek_client.httpx.Client") as mock_http:
            mock_http.return_value.__enter__.return_value.post.return_value = mock_resp
            res = client.generate_text("uji ringkas")
        self.assertEqual(res, "ok")
        self.assertEqual(mock_http.call_args.kwargs["timeout"], 15.0)
        sent_payload = mock_http.return_value.__enter__.return_value.post.call_args.kwargs["json"]
        self.assertEqual(sent_payload.get("reasoning"), {"enabled": False})


if __name__ == "__main__":
    unittest.main()
