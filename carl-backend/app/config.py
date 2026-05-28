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
    gmail_enabled: bool = False
    gmail_service_account_json: str = ""
    advisor_notification_email: str = ""
    disable_poll_loop: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()
