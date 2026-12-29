"""Configuration and provider settings for PokoTrip."""

from __future__ import annotations

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"

    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o-mini"

    ollama_base_url: str = ""
    ollama_model: str = "qwen2.5:7b"

    google_maps_api_key: str = ""

    pokotrip_db_path: str = "data/pokotrip.sqlite3"
    pokotrip_user_agent: str = "PokoTrip/0.1 (cozy-travel-agent; https://github.com/NDPT-LA)"
    http_timeout_seconds: float = 15.0

    @property
    def db_path(self) -> Path:
        path = Path(self.pokotrip_db_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def active_llm_providers(self) -> list[str]:
        providers: list[str] = []
        if self.gemini_api_key.strip():
            providers.append("gemini")
        if self.groq_api_key.strip():
            providers.append("groq")
        if self.openai_api_key.strip():
            providers.append("openai")
        if self.ollama_base_url.strip():
            providers.append("ollama")
        return providers


def get_settings() -> Settings:
    return Settings()
