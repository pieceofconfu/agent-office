"""Unit tests for LLMConfig, .env loading, request builders, and response parsing."""
from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from core.llm_client import (
    AsyncLLMClient,
    LLMConfig,
    LLMError,
    build_request_spec,
    extract_response_text,
    load_dotenv_file,
)


class TestLLMClient(unittest.TestCase):
    def test_demo_config_is_not_live(self) -> None:
        cfg = LLMConfig(provider="demo", api_key="")
        self.assertFalse(cfg.is_live)
        self.assertEqual(cfg.public_summary()["mode"], "demo")

    def test_build_request_spec_providers(self) -> None:
        e_url, e_hdrs, e_payload = build_request_spec(
            LLMConfig(provider="evren", api_key="evren_secret"), "sys", "usr"
        )
        self.assertEqual(e_url, "https://evren-llmapi.ssyz.org.tr/v1/messages")
        self.assertEqual(e_hdrs["Authorization"], "Bearer evren_secret")
        self.assertEqual(e_hdrs["x-api-key"], "evren_secret")
        self.assertEqual(e_payload["model"], "deepseek-v4.1-flash")

        g_url, _, g_payload = build_request_spec(
            LLMConfig(provider="gemini", api_key="secret-g"), "sys", "usr"
        )
        self.assertIn("gemini-2.5-flash:generateContent", g_url)
        self.assertEqual(g_payload["contents"][0]["parts"][0]["text"], "usr")

        a_url, a_hdrs, a_payload = build_request_spec(
            LLMConfig(provider="anthropic", api_key="secret-a"), "sys", "usr"
        )
        self.assertIn("api.anthropic.com", a_url)
        self.assertEqual(a_hdrs["x-api-key"], "secret-a")
        self.assertEqual(a_payload["system"], "sys")

        o_url, o_hdrs, o_payload = build_request_spec(
            LLMConfig(provider="openai", api_key="secret-o", model="gpt-4.1-mini"),
            "sys",
            "usr",
        )
        self.assertIn("api.openai.com", o_url)
        self.assertEqual(o_hdrs["Authorization"], "Bearer secret-o")
        self.assertEqual(o_payload["model"], "gpt-4.1-mini")

    def test_build_request_spec_rejects_demo(self) -> None:
        with self.assertRaises(LLMError):
            build_request_spec(LLMConfig(provider="demo"), "sys", "usr")

    def test_extract_response_text_happy_and_empty(self) -> None:
        self.assertEqual(
            extract_response_text(
                "gemini", {"candidates": [{"content": {"parts": [{"text": "ok"}]}}]}
            ),
            "ok",
        )
        self.assertEqual(
            extract_response_text(
                "anthropic", {"content": [{"type": "text", "text": "merhaba"}]}
            ),
            "merhaba",
        )
        self.assertEqual(
            extract_response_text(
                "openai", {"choices": [{"message": {"content": "tamam"}}]}
            ),
            "tamam",
        )
        self.assertEqual(
            extract_response_text(
                "evren", {"content": [{"type": "text", "text": "evren-ok"}]}
            ),
            "evren-ok",
        )
        self.assertEqual(
            extract_response_text(
                "evren", {"choices": [{"message": {"content": "evren-fallback"}}]}
            ),
            "evren-fallback",
        )
        with self.assertRaises(LLMError):
            extract_response_text("evren", {"content": []})
        with self.assertRaises(LLMError):
            extract_response_text("gemini", {"candidates": []})
        with self.assertRaises(LLMError):
            extract_response_text("anthropic", {"content": []})

    def test_update_config_validation(self) -> None:
        client = AsyncLLMClient(LLMConfig(provider="demo"))
        cfg = client.update_config("gemini", "test-key", "gemini-2.5-pro")
        self.assertTrue(cfg.is_live)
        self.assertEqual(cfg.effective_model(), "gemini-2.5-pro")

        with self.assertRaises(ValueError):
            client.update_config("unknown_provider", "abc")

        demo_cfg = client.update_config("gemini", "")
        self.assertFalse(demo_cfg.is_live)

    def test_load_dotenv_file(self) -> None:
        key_name = "AJAN_OFISI_TEST_TEMP_KEY"
        os.environ.pop(key_name, None)
        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / ".env"
            env_file.write_text(f'# comment\n{key_name}="hello123"\n', encoding="utf-8")
            loaded = load_dotenv_file(env_file)
            self.assertEqual(loaded[key_name], "hello123")
            self.assertEqual(os.environ.get(key_name), "hello123")
        os.environ.pop(key_name, None)


if __name__ == "__main__":
    unittest.main(verbosity=2)
