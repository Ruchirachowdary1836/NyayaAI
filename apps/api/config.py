"""Configuration for NyayaAI FastAPI server."""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "NyayaAI Legal Platform API"
    app_version: str = "2.0.0"
    app_env: str = "development"
    log_level: str = "INFO"

    database_url: str = "sqlite:///data/processed/nyayaai_v2.db"
    redis_url: str = ""

    jwt_secret_key: str = "nyayaai-local-dev-secret-change-in-production-32chars"
    jwt_expire_minutes: int = 120
    initial_admin_username: str = ""
    initial_admin_password: str = ""
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173"

    llm_provider: str = "groq"
    llm_model: str = ""
    llm_api_key: str = ""
    llm_base_url: str = ""

    rate_limit_per_minute: int = 120
    dpdp_retention_days: int = 90
    corpus_version: str = "2024.07-bns-v1"

    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "http://localhost:3001"

    @property
    def cors_origin_list(self) -> list[str]:
        raw = self.cors_origins.strip()
        if raw.startswith("["):
            import json

            try:
                parsed = json.loads(raw)
                if isinstance(parsed, list):
                    return [str(o).strip() for o in parsed if str(o).strip()]
            except Exception:
                pass
        return [o.strip() for o in raw.split(",") if o.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
