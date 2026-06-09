from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from app.config import get_settings
from app.core.database import SessionLocal
from app.core.logging import get_logger
from app.services.pipeline import DailyPipeline

logger = get_logger(__name__)
scheduler = BackgroundScheduler()


def run_daily_job() -> None:
    logger.info("scheduled_daily_job_triggered")
    db = SessionLocal()
    try:
        DailyPipeline(db).run()
    except Exception as e:
        logger.error("scheduled_job_failed", error=str(e))
    finally:
        db.close()


def start_scheduler() -> BackgroundScheduler | None:
    import os

    if os.environ.get("DISABLE_SCHEDULER") == "1":
        logger.info("scheduler_disabled")
        return None

    settings = get_settings()
    trigger = CronTrigger(
        hour=settings.daily_job_hour,
        minute=settings.daily_job_minute,
        timezone=settings.scheduler_timezone,
    )
    scheduler.add_job(
        run_daily_job,
        trigger=trigger,
        id="daily_fx_analysis",
        replace_existing=True,
    )
    scheduler.start()
    logger.info(
        "scheduler_started",
        hour=settings.daily_job_hour,
        minute=settings.daily_job_minute,
        timezone=settings.scheduler_timezone,
    )
    return scheduler


def stop_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("scheduler_stopped")
