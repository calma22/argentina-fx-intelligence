from datetime import date

from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db_session
from app.services.pipeline import DailyPipeline

router = APIRouter(prefix="/api/v1", tags=["Pipeline"])


@router.post("/pipeline/run")
def run_pipeline(
    background_tasks: BackgroundTasks,
    target_date: date | None = None,
    async_run: bool = True,
    db: Session = Depends(get_db_session),
):
    if async_run:
        background_tasks.add_task(_run_pipeline_task, target_date)
        return {"status": "started", "message": "Daily pipeline running in background"}
    report = DailyPipeline(db).run(target_date)
    return {"status": "completed", "report": report}


def _run_pipeline_task(target_date: date | None) -> None:
    from app.core.database import SessionLocal

    db = SessionLocal()
    try:
        DailyPipeline(db).run(target_date)
    finally:
        db.close()
