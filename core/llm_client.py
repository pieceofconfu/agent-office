"""Lightweight async LLM adapter supporting Gemini, Anthropic, and OpenAI."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import aiohttp

EVREN_DEFAULT_BASE_URL = "https://evren-llmapi.ssyz.org.tr"

DEFAULT_MODELS: dict[str, str] = {
    "evren": "deepseek-v4.1-flash",
    "gemini": "gemini-2.5-flash",
    "anthropic": "claude-sonnet-4-5",
    "openai": "gpt-4o-mini",
}

ENV_KEY_MAP: dict[str, str] = {
    "evren": "EVREN_API_KEY",
    "gemini": "GEMINI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "openai": "OPENAI_API_KEY",
}


class LLMError(RuntimeError):
    """Raised when an upstream LLM API request fails."""


@dataclass
class LLMConfig:
    """Active provider settings (falls back to demo mode when api_key is empty)."""

    provider: str = "demo"
    api_key: str = ""
    model: str = ""
    base_url: str = ""

    @property
    def is_live(self) -> bool:
        return self.provider in DEFAULT_MODELS and bool(self.api_key.strip())

    def effective_model(self) -> str:
        if self.model.strip():
            return self.model.strip()
        return DEFAULT_MODELS.get(self.provider, "demo-simulator")

    def effective_base_url(self) -> str:
        if self.base_url.strip():
            return self.base_url.strip().rstrip("/")
        if self.provider == "evren":
            return EVREN_DEFAULT_BASE_URL
        return ""

    def public_summary(self) -> dict[str, Any]:
        return {
            "provider": self.provider if self.is_live else "demo",
            "mode": "live" if self.is_live else "demo",
            "model": self.effective_model(),
            "base_url": self.effective_base_url(),
            "has_key": self.is_live,
        }


def load_dotenv_file(env_path: Path) -> dict[str, str]:
    """Parse simple KEY=VALUE pairs from a .env file into os.environ (non-overwriting)."""
    loaded: dict[str, str] = {}
    if not env_path.is_file():
        return loaded

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip("\"'")
        if not key:
            continue
        loaded[key] = value
        os.environ.setdefault(key, value)
    return loaded


def detect_config_from_env() -> LLMConfig:
    """Pick the first configured LLM provider from environment variables."""
    forced = os.getenv("AGENT_OFFICE_PROVIDER", "").strip().lower()
    model = os.getenv("AGENT_OFFICE_MODEL", "").strip()
    evren_url = os.getenv("EVREN_BASE_URL", "").strip() or os.getenv("ANTHROPIC_BASE_URL", "").strip()

    if forced in ENV_KEY_MAP:
        key = os.getenv(ENV_KEY_MAP[forced], "").strip()
        if not key and forced == "evren":
            key = os.getenv("ANTHROPIC_AUTH_TOKEN", "").strip()
        if key:
            return LLMConfig(
                provider=forced,
                api_key=key,
                model=model,
                base_url=evren_url if forced == "evren" else "",
            )

    evren_key = os.getenv("EVREN_API_KEY", "").strip()
    if not evren_key and evren_url:
        evren_key = os.getenv("ANTHROPIC_AUTH_TOKEN", "").strip()
    if evren_key:
        return LLMConfig(
            provider="evren",
            api_key=evren_key,
            model=model or os.getenv("ANTHROPIC_MODEL", "").strip(),
            base_url=evren_url or EVREN_DEFAULT_BASE_URL,
        )

    for provider in ("gemini", "anthropic", "openai"):
        key = os.getenv(ENV_KEY_MAP[provider], "").strip()
        if key:
            return LLMConfig(provider=provider, api_key=key, model=model)

    return LLMConfig(provider="demo", api_key="", model="")


def build_request_spec(
    config: LLMConfig,
    system_prompt: str,
    user_prompt: str,
) -> tuple[str, dict[str, str], dict[str, Any]]:
    """Build (url, headers, json_payload) for the chosen provider."""
    if not config.is_live:
        raise LLMError("Canlı LLM çağrısı için geçerli bir API anahtarı gerekli.")

    model = config.effective_model()
    provider = config.provider

    if provider == "evren":
        base = config.effective_base_url() or EVREN_DEFAULT_BASE_URL
        url = f"{base}/v1/messages"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {config.api_key}",
            "x-api-key": config.api_key,
            "anthropic-version": "2023-06-01",
        }
        payload = {
            "model": model,
            "max_tokens": 2048,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_prompt}],
        }
        return url, headers, payload

    if provider == "gemini":
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent?key={config.api_key}"
        )
        headers = {"Content-Type": "application/json"}
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        }
        return url, headers, payload

    if provider == "anthropic":
        url = "https://api.anthropic.com/v1/messages"
        headers = {
            "Content-Type": "application/json",
            "x-api-key": config.api_key,
            "anthropic-version": "2023-06-01",
        }
        payload = {
            "model": model,
            "max_tokens": 2048,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_prompt}],
        }
        return url, headers, payload

    if provider == "openai":
        url = "https://api.openai.com/v1/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {config.api_key}",
        }
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        return url, headers, payload

    raise LLMError(f"Desteklenmeyen sağlayıcı: {provider}")


def extract_response_text(provider: str, data: dict[str, Any]) -> str:
    """Extract plain assistant text from a provider JSON response."""
    if provider == "gemini":
        candidates = data.get("candidates") or []
        if not candidates:
            raise LLMError("Gemini yanıtında candidate bulunamadı.")
        parts = (candidates[0].get("content") or {}).get("parts") or []
        text = "\n".join(p.get("text", "") for p in parts if p.get("text")).strip()
        if not text:
            raise LLMError("Gemini boş metin döndürdü.")
        return text

    if provider in ("anthropic", "evren"):
        blocks = data.get("content") or []
        text = "\n".join(
            b.get("text", "") for b in blocks if b.get("type") == "text" and b.get("text")
        ).strip()
        if text:
            return text
        choices = data.get("choices") or []
        if choices:
            fallback = ((choices[0].get("message") or {}).get("content") or "").strip()
            if fallback:
                return fallback
        raise LLMError(f"{provider.capitalize()} boş metin döndürdü.")

    if provider == "openai":
        choices = data.get("choices") or []
        if not choices:
            raise LLMError("OpenAI yanıtında choice bulunamadı.")
        text = ((choices[0].get("message") or {}).get("content") or "").strip()
        if not text:
            raise LLMError("OpenAI boş metin döndürdü.")
        return text

    raise LLMError(f"Desteklenmeyen sağlayıcı: {provider}")


class AsyncLLMClient:
    """Mutable async LLM gateway shared across agents in the office."""

    def __init__(self, config: LLMConfig | None = None, timeout_seconds: float = 90.0) -> None:
        self.config = config or detect_config_from_env()
        self.timeout_seconds = timeout_seconds

    def update_config(
        self,
        provider: str,
        api_key: str,
        model: str = "",
        base_url: str = "",
    ) -> LLMConfig:
        clean_provider = provider.strip().lower()
        clean_key = api_key.strip()
        clean_model = model.strip()
        clean_url = base_url.strip().rstrip("/")

        if clean_provider == "demo" or not clean_key:
            self.config = LLMConfig(provider="demo", api_key="", model="", base_url="")
            return self.config

        if clean_provider not in DEFAULT_MODELS:
            raise ValueError(f"Geçersiz sağlayıcı: {provider}")

        self.config = LLMConfig(
            provider=clean_provider,
            api_key=clean_key,
            model=clean_model,
            base_url=clean_url,
        )
        return self.config

    async def complete(self, system_prompt: str, user_prompt: str) -> str:
        url, headers, payload = build_request_spec(self.config, system_prompt, user_prompt)
        timeout = aiohttp.ClientTimeout(total=self.timeout_seconds)

        try:
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.post(url, headers=headers, json=payload) as resp:
                    body = await resp.json(content_type=None)
                    if resp.status >= 400:
                        detail = _extract_error_message(body, resp.status)
                        raise LLMError(detail)
        except LLMError:
            raise
        except Exception as exc:
            raise LLMError(f"Bağlantı hatası: {exc}") from exc

        return extract_response_text(self.config.provider, body)


def _extract_error_message(body: Any, status: int) -> str:
    if isinstance(body, dict):
        err = body.get("error")
        if isinstance(err, dict) and err.get("message"):
            return f"HTTP {status}: {err['message']}"
        if isinstance(err, str) and err:
            return f"HTTP {status}: {err}"
    return f"HTTP {status}: API isteği başarısız oldu."
