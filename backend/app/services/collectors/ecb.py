from datetime import date, datetime, timedelta

from sqlalchemy.dialects.postgresql import insert

from app.core.logging import get_logger
from app.models.exchange_rate import ExchangeRate
from app.services.collectors.base import BaseCollector

logger = get_logger(__name__)


class ECBCollector(BaseCollector):
    """European Central Bank reference exchange rates."""

    name = "ecb"
    BASE_URL = "https://data-api.ecb.europa.eu/service/data/EXR"

    def collect(self, target_date: date | None = None) -> dict:
        target = target_date or date.today()
        results: dict = {"rates": [], "errors": []}

        try:
            eur_usd = self._fetch_rate("USD", target)
            if eur_usd:
                self._upsert_rate(target, "EUR/USD", eur_usd)
                results["rates"].append({"pair": "EUR/USD", "rate": eur_usd})

            eur_ars = self._fetch_rate("ARS", target)
            if eur_ars:
                self._upsert_rate(target, "EUR/ARS", eur_ars)
                results["rates"].append({"pair": "EUR/ARS", "rate": eur_ars})

            if eur_usd and eur_ars and eur_usd > 0:
                usd_ars = eur_ars / eur_usd
                self._upsert_rate(target, "USD/ARS", usd_ars, source="ecb_derived")
                results["rates"].append({"pair": "USD/ARS", "rate": usd_ars})

        except Exception as e:
            logger.error("ecb_collection_failed", error=str(e))
            results["errors"].append(str(e))

        self.db.commit()
        return results

    def _fetch_rate(self, currency: str, target: date) -> float | None:
        for days_back in range(10):
            check_date = target - timedelta(days=days_back)
            url = (
                f"{self.BASE_URL}/D.{currency}.EUR.SP00.A"
                f"?startPeriod={check_date}&endPeriod={check_date}&format=jsondata"
            )
            try:
                response = self.fetch(url)
                data = response.json()
                observations = (
                    data.get("dataSets", [{}])[0]
                    .get("series", {})
                    .get("0:0:0:0:0", {})
                    .get("observations", {})
                )
                if observations:
                    value = float(observations["0"][0])
                    return value
            except Exception:
                continue
        return None

    def _upsert_rate(
        self, target: date, pair: str, rate: float, source: str = "ecb"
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
