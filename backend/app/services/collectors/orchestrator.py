from datetime import date

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.services.collectors.bcra import BCRACollector
from app.services.collectors.ecb import ECBCollector
from app.services.collectors.exchangerate_api import ExchangeRateAPICollector
from app.services.collectors.indec import INDECCollector
from app.services.collectors.markets import MarketsCollector
from app.services.collectors.wise import WiseCollector

logger = get_logger(__name__)


class DataCollectionOrchestrator:
    """Runs all data collectors in sequence."""

    def __init__(self, db: Session):
        self.db = db
        self.collectors = [
            ECBCollector,
            ExchangeRateAPICollector,
            WiseCollector,
            INDECCollector,
            BCRACollector,
            MarketsCollector,
        ]

    def run_all(self, target_date: date | None = None) -> dict:
        target = target_date or date.today()
        summary: dict = {"date": str(target), "collectors": {}, "errors": []}

        for collector_cls in self.collectors:
            name = collector_cls.name
            try:
                with collector_cls(self.db) as collector:
                    result = collector.collect(target)
                    summary["collectors"][name] = result
                    if result.get("errors"):
                        summary["errors"].extend(
                            [f"{name}: {e}" for e in result["errors"]]
                        )
            except Exception as e:
                logger.error("collector_failed", collector=name, error=str(e))
                summary["errors"].append(f"{name}: {str(e)}")

        logger.info("data_collection_complete", date=str(target), errors=len(summary["errors"]))
        return summary
