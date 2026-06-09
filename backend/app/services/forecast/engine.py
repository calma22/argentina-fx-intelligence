from datetime import date, datetime, timedelta

import numpy as np
import pandas as pd
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.exchange_rate import ExchangeRate
from app.models.forecast import Forecast
from app.models.inflation import InflationData
from app.models.market import CountryRisk as CountryRiskModel
from app.services.forecast.models import ARIMAForecaster, ProphetForecaster, XGBoostForecaster

logger = get_logger(__name__)

HORIZONS = [7, 30, 90]
METRICS = {
    "EUR/ARS": ("exchange_rates", "EUR/ARS"),
    "inflation_monthly": ("inflation_data", "monthly"),
    "country_risk": ("country_risk", "country_risk_points"),
}


class ForecastEngine:
    def __init__(self, db: Session):
        self.db = db
        self.arima = ARIMAForecaster()
        self.prophet = ProphetForecaster()
        self.xgboost = XGBoostForecaster()

    def run_all(self, forecast_date: date | None = None) -> dict:
        target = forecast_date or date.today()
        results: dict = {"forecasts": [], "errors": []}

        for metric, _ in METRICS.items():
            try:
                series = self._load_series(metric)
                if len(series) < 10:
                    series = self._generate_synthetic_series(metric)
                forecasts = self._forecast_metric(target, metric, series)
                results["forecasts"].extend(forecasts)
            except Exception as e:
                logger.error("forecast_failed", metric=metric, error=str(e))
                results["errors"].append(f"{metric}: {str(e)}")

        self.db.commit()
        return results

    def _load_series(self, metric: str) -> pd.Series:
        if metric == "EUR/ARS":
            stmt = (
                select(ExchangeRate)
                .where(ExchangeRate.pair == "EUR/ARS")
                .order_by(ExchangeRate.date)
            )
            rows = self.db.execute(stmt).scalars().all()
            if rows:
                return pd.Series(
                    {r.date: r.rate for r in rows},
                    name=metric,
                ).sort_index()

        if metric == "inflation_monthly":
            stmt = (
                select(InflationData)
                .where(InflationData.metric_type == "monthly")
                .order_by(InflationData.date)
            )
            rows = self.db.execute(stmt).scalars().all()
            if rows:
                return pd.Series(
                    {r.date: r.value for r in rows},
                    name=metric,
                ).sort_index()

        if metric == "country_risk":
            stmt = select(CountryRiskModel).order_by(CountryRiskModel.date)
            rows = self.db.execute(stmt).scalars().all()
            if rows:
                return pd.Series(
                    {r.date: r.country_risk_points for r in rows},
                    name=metric,
                ).sort_index()

        return pd.Series(dtype=float)

    def _generate_synthetic_series(self, metric: str) -> pd.Series:
        """Bootstrap synthetic history when DB has insufficient data."""
        today = date.today()
        dates = [today - timedelta(days=i) for i in range(90, 0, -1)]

        if metric == "EUR/ARS":
            base = 1100
            values = [base * (1 + 0.003) ** i + np.random.normal(0, 5) for i in range(90)]
        elif metric == "inflation_monthly":
            values = [2.4 + np.random.normal(0, 0.3) for _ in range(90)]
        else:
            values = [1550 + np.random.normal(0, 50) for _ in range(90)]

        return pd.Series(values, index=dates, name=metric)

    def _forecast_metric(
        self, forecast_date: date, metric: str, series: pd.Series
    ) -> list[dict]:
        results = []
        models = [
            ("arima", self.arima),
            ("prophet", self.prophet),
            ("xgboost", self.xgboost),
        ]

        for horizon in HORIZONS:
            predictions: list[float] = []
            for model_name, forecaster in models:
                try:
                    pred = forecaster.predict(series, horizon)
                    predictions.append(pred["value"])
                    self._save_forecast(
                        forecast_date,
                        forecast_date + timedelta(days=horizon),
                        metric,
                        model_name,
                        pred["value"],
                        pred.get("lower"),
                        pred.get("upper"),
                        horizon,
                    )
                except Exception as e:
                    logger.warning("model_forecast_failed", model=model_name, error=str(e))

            if predictions:
                ensemble = float(np.mean(predictions))
                self._save_forecast(
                    forecast_date,
                    forecast_date + timedelta(days=horizon),
                    metric,
                    "ensemble",
                    ensemble,
                    min(predictions),
                    max(predictions),
                    horizon,
                )
                results.append({
                    "metric": metric,
                    "horizon_days": horizon,
                    "value": ensemble,
                    "model": "ensemble",
                })

        return results

    def _save_forecast(
        self,
        forecast_date: date,
        target_date: date,
        metric: str,
        model: str,
        value: float,
        lower: float | None,
        upper: float | None,
        horizon: int,
    ) -> None:
        stmt = insert(Forecast).values(
            forecast_date=forecast_date,
            target_date=target_date,
            metric=metric,
            model=model,
            predicted_value=value,
            lower_bound=lower,
            upper_bound=upper,
            horizon_days=horizon,
            created_at=datetime.utcnow(),
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=["forecast_date", "target_date", "metric", "model"],
            set_={
                "predicted_value": value,
                "lower_bound": lower,
                "upper_bound": upper,
                "created_at": datetime.utcnow(),
            },
        )
        self.db.execute(stmt)
