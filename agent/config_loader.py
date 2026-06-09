"""Load user configuration from config.json."""

import json
import os
from pathlib import Path


def _config_search_paths() -> list[Path]:
    root = Path(__file__).resolve().parent.parent
    paths: list[Path] = [root / "config.json"]

    if env_path := os.environ.get("ARGFX_CONFIG"):
        paths.insert(0, Path(env_path))

    if os.name == "nt":
        program_data = os.environ.get("PROGRAMDATA", "C:\\ProgramData")
        paths.append(Path(program_data) / "ArgentinaFX" / "config.json")
    else:
        paths.append(Path("/etc/argentina-fx/config.json"))

    return paths


def load_user_config() -> dict:
    for path in _config_search_paths():
        if path.is_file():
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            os.environ.setdefault("ARGFX_CONFIG_LOADED", str(path))
            return data
    return {}


def apply_config_to_env(cfg: dict) -> None:
    """Map config.json values to environment variables for Settings."""
    mapping = {
        "wise_api_token": "WISE_API_TOKEN",
        "exchangerate_api_key": "EXCHANGERATE_API_KEY",
        "openai_api_key": "OPENAI_API_KEY",
        "telegram_bot_token": "TELEGRAM_BOT_TOKEN",
        "telegram_chat_id": "TELEGRAM_CHAT_ID",
    }
    for key, env_key in mapping.items():
        if key in cfg and cfg[key]:
            os.environ[env_key] = str(cfg[key])

    schedule = cfg.get("schedule", {})
    if hour := schedule.get("hour"):
        os.environ["DAILY_JOB_HOUR"] = str(hour)
    if minute := schedule.get("minute"):
        os.environ["DAILY_JOB_MINUTE"] = str(minute)
    if tz := schedule.get("timezone"):
        os.environ["SCHEDULER_TIMEZONE"] = str(tz)
