"""
Argentina FX Intelligence — 24/7 background agent.

Runs as a Windows Service or Linux systemd daemon.
Collects data daily, computes score, sends Telegram notification.
Optional local API on http://localhost:8000
"""

import logging
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "agent"))

os.chdir(ROOT / "backend")
os.environ.setdefault("DATABASE_URL", "postgresql://argfx@localhost:5432/argentina_fx")
os.environ.setdefault("LOG_LEVEL", "INFO")

from agent.config_loader import apply_config_to_env, load_user_config
from agent.postgres_manager import start_postgres

apply_config_to_env(load_user_config())

LOG_DIR = ROOT / "logs"
LOG_DIR.mkdir(exist_ok=True)
logging.basicConfig(
    level=getattr(logging, os.environ.get("LOG_LEVEL", "INFO")),
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / "agent.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger("argfx-agent")


def run_migrations() -> None:
    import subprocess
    venv_python = ROOT / "backend" / "venv" / "Scripts" / "python.exe"
    if not venv_python.exists():
        venv_python = ROOT / "backend" / "venv" / "bin" / "python"
    alembic = ROOT / "backend" / "venv" / "Scripts" / "alembic.exe"
    if not alembic.exists():
        alembic = ROOT / "backend" / "venv" / "bin" / "alembic"
    subprocess.run([str(alembic), "upgrade", "head"], check=True, cwd=ROOT / "backend")


def maybe_first_run() -> None:
    """Run pipeline on first start if no score exists yet."""
    try:
        from app.core.database import SessionLocal
        from app.models.score import DailyScore
        from app.services.pipeline import DailyPipeline
        from sqlalchemy import select

        db = SessionLocal()
        try:
            score = db.execute(select(DailyScore).limit(1)).scalar_one_or_none()
            if score is None:
                logger.info("First run — executing initial pipeline...")
                DailyPipeline(db).run()
        finally:
            db.close()
    except Exception as e:
        logger.warning("First-run pipeline skipped: %s", e)


def main() -> None:
    logger.info("Argentina FX Intelligence agent starting...")
    config_path = os.environ.get("ARGFX_CONFIG_LOADED", "config.json (not found — using defaults)")
    logger.info("Config: %s", config_path)

    start_postgres()
    logger.info("PostgreSQL ready")

    run_migrations()
    logger.info("Database migrations applied")

    maybe_first_run()

    import uvicorn
    from app.config import get_settings

    settings = get_settings()
    logger.info(
        "Scheduler active — daily job at %02d:%02d %s",
        settings.daily_job_hour,
        settings.daily_job_minute,
        settings.scheduler_timezone,
    )
    logger.info("Local API: http://localhost:%d/docs", settings.api_port)

    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=settings.api_port,
        log_level=settings.log_level.lower(),
    )


if __name__ == "__main__":
    main()
