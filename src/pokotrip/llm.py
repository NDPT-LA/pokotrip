"""Free-tier LLM provider chain (Gemini -> Groq -> OpenAI-compatible -> Ollama -> deterministic)."""

from __future__ import annotations

import json
import re
from typing import Any

import httpx

from pokotrip.config import Settings

JSON_BLOCK_RE = re.compile(r"```(?:json)?\s*(\{.*\}|\[.*\])\s*```", re.DOTALL)


def _extract_json(text: str) -> Any | None:
    text = text.strip()
    m = JSON_BLOCK_RE.search(text)
    candidate = m.group(1) if m else text
    try:
        return json.loads(candidate)
    except Exception:
        # Try first brace to last brace
        start = candidate.find("{")
        end = candidate.rfind("}")
        if start != -1 and end > start:
            try:
                return json.loads(candidate[start : end + 1])
            except Exception:
                return None
    return None


class LLMProviderChain:
    """Calls whichever free-tier provider key is configured, failing over cleanly."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.last_provider: str = "deterministic"

    async def complete_json(self, system_prompt: str, user_prompt: str) -> dict[str, Any] | None:
        providers = self.settings.active_llm_providers()
        if not providers:
            self.last_provider = "deterministic"
            return None

        for provider in providers:
            try:
                raw = await self._call_provider(provider, system_prompt, user_prompt)
                if raw:
                    parsed = _extract_json(raw)
                    if isinstance(parsed, dict):
                        self.last_provider = provider
                        return parsed
            except Exception:
                continue

        self.last_provider = "deterministic"
        return None

    async def _call_provider(self, provider: str, system_prompt: str, user_prompt: str) -> str:
        timeout = max(self.settings.http_timeout_seconds, 20.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            if provider == "gemini":
                url = (
                    f"https://generativelanguage.googleapis.com/v1beta/models/"
                    f"{self.settings.gemini_model}:generateContent"
                    f"?key={self.settings.gemini_api_key}"
                )
                payload = {
                    "systemInstruction": {"parts": [{"text": system_prompt}]},
                    "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                    "generationConfig": {
                        "temperature": 0.4,
                        "responseMimeType": "application/json",
                    },
                }
                resp = await client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()
                return data["candidates"][0]["content"]["parts"][0]["text"]

            if provider == "groq":
                resp = await client.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={"Authorization": f"Bearer {self.settings.groq_api_key}"},
                    json={
                        "model": self.settings.groq_model,
                        "temperature": 0.4,
                        "response_format": {"type": "json_object"},
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                    },
                )
                resp.raise_for_status()
                return resp.json()["choices"][0]["message"]["content"]

            if provider == "openai":
                base = self.settings.openai_base_url.rstrip("/")
                resp = await client.post(
                    f"{base}/chat/completions",
                    headers={"Authorization": f"Bearer {self.settings.openai_api_key}"},
                    json={
                        "model": self.settings.openai_model,
                        "temperature": 0.4,
                        "response_format": {"type": "json_object"},
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                    },
                )
                resp.raise_for_status()
                return resp.json()["choices"][0]["message"]["content"]

            if provider == "ollama":
                base = self.settings.ollama_base_url.rstrip("/")
                resp = await client.post(
                    f"{base}/api/chat",
                    json={
                        "model": self.settings.ollama_model,
                        "stream": False,
                        "format": "json",
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                    },
                )
                resp.raise_for_status()
                return resp.json()["message"]["content"]

        return ""
