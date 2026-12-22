"""Application configuration and model pricing settings."""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables or .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    llm_provider: Literal["mock", "openrouter"] = "mock"
    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_site_url: str = "https://github.com/phoenixth/dental-ai-assistant-poc"
    openrouter_app_name: str = "dental-ai-assistant-poc"

    fast_model: str = "google/gemini-2.0-flash-001"
    strong_model: str = "anthropic/claude-3.5-sonnet"

    knowledge_base_dir: str = "data/knowledge_base"
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    top_k: int = 3


# Approximate USD per 1M tokens (input, output) for cost tracking & KPI reporting
MODEL_PRICING_USD_PER_1M: dict[str, tuple[float, float]] = {
    "deepseek/deepseek-v4.1-flash": (0.13, 0.59),
    "deepseek/deepseek-v4.1-flash-1214": (0.034, 0.46),
    "google/gemini-2.0-flash-001": (0.10, 0.40),
    "anthropic/claude-3.5-sonnet": (3.00, 15.00),
    "openai/gpt-4o-mini": (0.15, 0.60),
    "mock-fast": (0.10, 0.40),
    "mock-strong": (3.00, 15.00),
}


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
