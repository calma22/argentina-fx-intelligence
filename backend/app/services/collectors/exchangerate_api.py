from datetime import date, datetime

from sqlalchemy.dialects.postgresql import insert

from app.config import get_settings
from app.core.logging import get_logger
from app.models.exchange_rate import ExchangeRate
from app.services.collectors.base import BaseCollector

logger = get_logger(__name__)


class ExchangeRateAPICollector(BaseCollector):
    """ExchangeRate-API.com provider."""

    name = "exchangerate_api"

    def collect(self, target_date: date | None = None) -> dict:
        target = target_date or date.today()
        settings = get_settings()
        results: dict = {"rates": [], "errors": []}

        api_key = settings.exchangerate_api_key or "demo"
        base_url = f"https://v6.exchangerate-api.com/v6/{api_key}/latest/EUR"

        try:
            response = self.fetch(base_url)
            data = response.json()
            if data.get("result") != "success":
                results["errors"].append(data.get("error-type", "unknown error"))
                return results

            rates = data.get("conversion_rates", {})
            eur_usd = rates.get("USD")
            eur_ars = rates.get("ARS")

            if eur_usd:
                self._upsert_rate(target, "EUR/USD", eur_usd)
                results["rates"].append({"pair": "EUR/USD", "rate": eur_usd})
            if eur_ars:
                self._upsert_rate(target, "EUR/ARS", eur_ars)
                results["rates"].append({"pair": "EUR/ARS", "rate": eur_ars})
            if eur_usd and eur_ars and eur_usd > 0:
                usd_ars = eur_ars / eur_usd
                self._upsert_rate(target, "USD/ARS", usd_ars, source="exchangerate_api_derived")
                results["rates"].append({"pair": "USD/ARS", "rate": usd_ars})

        except Exception as e:
            logger.error("exchangerate_api_failed", error=str(e))
            results["errors"].append(str(e))

        self.db.commit()
        return results

    def _upsert_rate(
        self, target: date, pair: str, rate: float, source: str = "exchangerate_api"
    ) -> None:
        stmt = insert(ExchangeRate).values(
            date=target,
            pair=pair,
            rate=rate,
            source=source,
            created_at=datetime.utcnow(),
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=["date", "pair", "source"],
            set_={"rate": rate, "created_at": datetime.utcnow()},
        )
        self.db.execute(stmt)
