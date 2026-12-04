from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Application configuration loaded from environment variables and optional .env file."""

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = f"sqlite:///{(BACKEND_ROOT / 'data' / 'citeguard.db').as_posix()}"
    crossref_mailto: str = ""
    openalex_api_key: str = ""
    semantic_scholar_api_key: str = ""
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    request_timeout_seconds: float = 8.0
    cache_ttl_hours: int = 24
    max_references_per_run: int = 20
    max_input_chars: int = 30000
    max_prompt_lab_references: int = 5

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    decision_policy_version: str = "1.0.0"

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def resolved_database_url(self) -> str:
        """Resolve relative sqlite:///./... paths relative to backend root."""
        url = self.database_url.strip()
        if url.startswith("sqlite:///./"):
            rel_path = url[len("sqlite:///./") :]
            abs_path = (BACKEND_ROOT / rel_path).resolve()
            return f"sqlite:///{abs_path.as_posix()}"
        return url

    @property
    def llm_available(self) -> bool:
        return bool(self.gemini_api_key.strip() and self.gemini_model.strip())


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
