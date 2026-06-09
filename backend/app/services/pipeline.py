import json
from datetime import date, datetime

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.daily_report import DailyReport
from app.services.collectors.orchestrator import DataCollectionOrchestrator
from app.services.decision.engine import DecisionEngine
from app.services.forecast.engine import ForecastEngine
from app.services.news.analyzer import NewsAnalyzer
from app.services.news.collector import NewsCollector
from app.services.notifications.telegram import TelegramNotifier

logger = get_logger(__name__)


class DailyPipeline:
    """Orchestrates the full daily analysis pipeline."""

    def __init__(self, db: Session):
        self.db = db

    def run(self, target_date: date | None = None) -> dict:
        target = target_date or date.today()
        logger.info("daily_pipeline_start", date=str(target))

        collection = DataCollectionOrchestrator(self.db).run_all(target)

        news_collector = NewsCollector(self.db)
        articles = news_collector.collect(days_back=1)

        analyzer = NewsAnalyzer(self.db)
        analyzer.analyze_pending()
        sentiment = analyzer.compute_daily_sentiment(target)

        forecasts = ForecastEngine(self.db).run_all(target)

        score_result = DecisionEngine(self.db).compute_score(target)

        report = {
            "date": str(target),
            "collection": collection,
            "sentiment": sentiment,
            "forecasts": forecasts.get("forecasts", []),
            "total_score": score_result["total_score"],
            "recommendation": score_result["recommendation"],
            "confidence": score_result["confidence"],
            "top_reasons": score_result["top_reasons"],
            "ai_explanation": score_result["ai_explanation"],
            "components": score_result["components"],
        }

        self._save_report(target, report)

        notifier = TelegramNotifier()
        notification_sent = notifier.send_daily_report_sync(report)
        if notification_sent:
            self._mark_notification_sent(target)

        logger.info(
            "daily_pipeline_complete",
            date=str(target),
            score=score_result["total_score"],
            notification_sent=notification_sent,
        )
        return report

    def _save_report(self, target: date, report: dict) -> None:
        stmt = insert(DailyReport).values(
            date=target,
            report_json=json.dumps(report, default=str),
            notification_sent=False,
            created_at=datetime.utcnow(),
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=["date"],
            set_={
                "report_json": json.dumps(report, default=str),
                "created_at": datetime.utcnow(),
            },
        )
        self.db.execute(stmt)
        self.db.commit()

    def _mark_notification_sent(self, target: date) -> None:
        from sqlalchemy import update

        stmt = (
            update(DailyReport)
            .where(DailyReport.date == target)
            .values(notification_sent=True)
        )
        self.db.execute(stmt)
        self.db.commit()
