import sys
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


def _bootstrap_user_config() -> None:
    """Load config.json into environment before Settings is instantiated."""
    try:
        root = Path(__file__).resolve().parents[2]
        agent_dir = root / "agent"
        if str(agent_dir) not in sys.path:
            sys.path.insert(0, str(agent_dir))
        from config_loader import apply_config_to_env, load_user_config

        apply_config_to_env(load_user_config())
    except Exception:
        pass


_bootstrap_user_config()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql://argfx:argfx_secret@localhost:5432/argentina_fx"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_secret_key: str = "change-me-in-production"
    cors_origins: str = "http://localhost:3000"

    wise_api_token: str = ""
    exchangerate_api_key: str = ""
    openai_api_key: str = ""

    telegram_bot_token: str = ""
    telegram_chat_id: str = ""

    scheduler_timezone: str = "America/Argentina/Buenos_Aires"
    daily_job_hour: int = 8
    daily_job_minute: int = 0

    log_level: str = "INFO"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
