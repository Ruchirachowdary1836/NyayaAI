"""Provider-agnostic LLM layer (Groq, Gemini, OpenAI, Anthropic, Ollama + grounded extractive fallback)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

import httpx

_PROVIDER_DEFAULTS: dict[str, tuple[str, str]] = {
    "groq": ("https://api.groq.com/openai/v1", "llama-3.3-70b-versatile"),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai", "gemini-2.0-flash"),
    "openai": ("https://api.openai.com/v1", "gpt-4o-mini"),
    "anthropic": ("https://api.anthropic.com/v1", "claude-3-5-sonnet-latest"),
    "ollama": ("http://localhost:11434", "llama3.1:8b"),
    "extractive": ("", "grounded-extractive-v1"),
}

# Approximate cost per 1K tokens (USD) for observability dashboards
_COST_PER_1K: dict[str, tuple[float, float]] = {
    "groq": (0.00059, 0.00079),
    "gemini": (0.00010, 0.00040),
    "openai": (0.00015, 0.00060),
    "anthropic": (0.00300, 0.01500),
    "ollama": (0.0, 0.0),
    "extractive": (0.0, 0.0),
}


@dataclass(frozen=True)
class LLMResponse:
    text: str
    provider: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    estimated_cost_usd: float


class LLMClient:
    """Unified async LLM client with free-tier-friendly defaults and offline grounded fallback."""

    def __init__(
        self,
        provider: str | None = None,
        model: str | None = None,
        api_key: str | None = None,
        base_url: str | None = None,
        timeout: float = 60.0,
    ) -> None:
        raw_provider = (provider or os.getenv("LLM_PROVIDER") or os.getenv("GENERATOR_PROVIDER") or "groq").lower()
        self.provider = raw_provider if raw_provider in _PROVIDER_DEFAULTS else "extractive"
        default_url, default_model = _PROVIDER_DEFAULTS[self.provider]
        self.base_url = (base_url or os.getenv("LLM_BASE_URL") or os.getenv("GENERATOR_API_BASE_URL") or default_url).rstrip("/")
        self.model = model or os.getenv("LLM_MODEL") or os.getenv("GENERATOR_MODEL") or default_model
        self.api_key = (
            api_key
            or os.getenv("LLM_API_KEY")
            or os.getenv("GROQ_API_KEY")
            or os.getenv("GEMINI_API_KEY")
            or os.getenv("OPENAI_API_KEY")
            or os.getenv("ANTHROPIC_API_KEY")
            or os.getenv("GENERATOR_API_KEY")
            or ""
        ).strip()
        self.timeout = timeout

    @property
    def is_remote_configured(self) -> bool:
        if self.provider == "extractive":
            return False
        if self.provider == "ollama":
            return bool(self.base_url and os.getenv("OLLAMA_ENABLED", "false").lower() == "true")
        return bool(self.api_key)

    def _estimate_cost(self, prompt_tokens: int, completion_tokens: int) -> float:
        in_rate, out_rate = _COST_PER_1K.get(self.provider, (0.0, 0.0))
        return round((prompt_tokens / 1000.0) * in_rate + (completion_tokens / 1000.0) * out_rate, 6)

    async def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        fallback_text: str = "",
        temperature: float = 0.0,
    ) -> LLMResponse:
        prompt_tokens = max(1, (len(system_prompt) + len(user_prompt)) // 4)
        if not self.is_remote_configured:
            text = fallback_text or "No remote LLM key configured; returning grounded statutory evidence."
            comp_tokens = max(1, len(text) // 4)
            return LLMResponse(
                text=text,
                provider="extractive",
                model="grounded-extractive-v1",
                prompt_tokens=prompt_tokens,
                completion_tokens=comp_tokens,
                estimated_cost_usd=0.0,
            )

        try:
            if self.provider == "anthropic":
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    resp = await client.post(
                        f"{self.base_url}/messages",
                        headers={
                            "x-api-key": self.api_key,
                            "anthropic-version": "2023-06-01",
                            "content-type": "application/json",
                        },
                        json={
                            "model": self.model,
                            "max_tokens": 1400,
                            "temperature": temperature,
                            "system": system_prompt,
                            "messages": [{"role": "user", "content": user_prompt}],
                        },
                    )
                    resp.raise_for_status()
                    data = resp.json()
                    text = data["content"][0]["text"].strip()
                    usage = data.get("usage", {})
                    pt = int(usage.get("input_tokens", prompt_tokens))
                    ct = int(usage.get("output_tokens", max(1, len(text) // 4)))
                    return LLMResponse(text, self.provider, self.model, pt, ct, self._estimate_cost(pt, ct))

            if self.provider == "ollama":
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    resp = await client.post(
                        f"{self.base_url}/api/generate",
                        json={
                            "model": self.model,
                            "system": system_prompt,
                            "prompt": user_prompt,
                            "stream": False,
                            "options": {"temperature": temperature},
                        },
                    )
                    resp.raise_for_status()
                    text = str(resp.json().get("response", "")).strip()
                    ct = max(1, len(text) // 4)
                    return LLMResponse(text, self.provider, self.model, prompt_tokens, ct, 0.0)

            # OpenAI-compatible (Groq, Gemini, OpenAI)
            payload: dict[str, Any] = {
                "model": self.model,
                "temperature": temperature,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            }
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json=payload,
                )
                resp.raise_for_status()
                data = resp.json()
                text = str(data["choices"][0]["message"]["content"]).strip()
                usage = data.get("usage", {})
                pt = int(usage.get("prompt_tokens", prompt_tokens))
                ct = int(usage.get("completion_tokens", max(1, len(text) // 4)))
                return LLMResponse(text, self.provider, self.model, pt, ct, self._estimate_cost(pt, ct))
        except Exception:
            if fallback_text:
                ct = max(1, len(fallback_text) // 4)
                return LLMResponse(fallback_text, "extractive", "grounded-extractive-v1", prompt_tokens, ct, 0.0)
            raise
