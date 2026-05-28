from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = "postgresql://carl:carl@localhost:5432/carl"
    shopware_api_url: str = "https://api.shop-ware.com"
    shopware_api_key: str = ""
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    poll_interval_seconds: int = 300
    gmail_routing_enabled: bool = False
    gmail_advisor_email: str = "advisor@example.com"
    log_level: str = "INFO"

    # Confidence thresholds (0.0–1.0)
    confidence_auto_approve_threshold: float = 0.85
    confidence_escalation_threshold: float = 0.60


@lru_cache
def get_settings() -> Settings:
    return Settings()
