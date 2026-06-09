from datetime import date, datetime

from sqlalchemy.dialects.postgresql import insert

from app.config import get_settings
from app.core.logging import get_logger
from app.models.exchange_rate import ExchangeRate
from app.services.collectors.base import BaseCollector

logger = get_logger(__name__)


class WiseCollector(BaseCollector):
    """Wise (TransferWise) mid-market rates."""

    name = "wise"

    def collect(self, target_date: date | None = None) -> dict:
        target = target_date or date.today()
        settings = get_settings()
        results: dict = {"rates": [], "errors": []}

        if not settings.wise_api_token:
            results["errors"].append("WISE_API_TOKEN not configured, skipping")
            return results

        try:
            for pair, source_cur, target_cur in [
                ("EUR/ARS", "EUR", "ARS"),
                ("EUR/USD", "EUR", "USD"),
                ("USD/ARS", "USD", "ARS"),
            ]:
                rate = self._fetch_wise_rate(source_cur, target_cur)
                if rate:
                    self._upsert_rate(target, pair, rate)
                    results["rates"].append({"pair": pair, "rate": rate})
        except Exception as e:
            logger.error("wise_collection_failed", error=str(e))
            results["errors"].append(str(e))

        self.db.commit()
        return results

    def _fetch_wise_rate(self, source: str, target: str) -> float | None:
        url = f"https://api.wise.com/v1/rates?source={source}&target={target}"
        headers = {"Authorization": f"Bearer {get_settings().wise_api_token}"}
        response = self.fetch(url, headers=headers)
        data = response.json()
        if data and isinstance(data, list) and len(data) > 0:
            return float(data[0].get("rate", 0))
        return None

    def _upsert_rate(self, target: date, pair: str, rate: float) -> None:
        stmt = insert(ExchangeRate).values(
            date=target,
            pair=pair,
            rate=rate,
            source="wise",
            created_at=datetime.utcnow(),
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=["date", "pair", "source"],
            set_={"rate": rate, "created_at": datetime.utcnow()},
        )
        self.db.execute(stmt)
