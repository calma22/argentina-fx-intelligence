import json
from datetime import date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.exchange_rate import ExchangeRate
from app.models.forecast import Forecast
from app.models.inflation import InflationData, InflationExpectation
from app.models.market import CountryRisk, MervalIndex
from app.models.news import NewsSentimentDaily
from app.models.reserves import CentralBankReserves
from app.models.score import DailyScore
from app.schemas.dashboard import RecommendationType

logger = get_logger(__name__)

WEIGHTS = {
    "exchange_rate": 0.25,
    "inflation_trend": 0.20,
    "expected_inflation": 0.15,
    "country_risk": 0.10,
    "reserves": 0.10,
    "political_risk": 0.10,
    "market_sentiment": 0.10,
}


class DecisionEngine:
    def __init__(self, db: Session):
        self.db = db

    def compute_score(self, target_date: date | None = None) -> dict:
        target = target_date or date.today()
        components = {
            "exchange_rate": self._score_exchange_rate(target),
            "inflation_trend": self._score_inflation_trend(target),
            "expected_inflation": self._score_expected_inflation(target),
            "country_risk": self._score_country_risk(target),
            "reserves": self._score_reserves(target),
            "political_risk": self._score_political_risk(target),
            "market_sentiment": self._score_market_sentiment(target),
        }

        total = sum(components[k] * WEIGHTS[k] for k in WEIGHTS)
        total = max(0, min(100, total))

        recommendation = self._get_recommendation(total)
        confidence = self._compute_confidence(components)
        reasons = self._generate_reasons(components, total)
        explanation = self._generate_explanation(components, total, recommendation, target)

        self._save_score(target, total, recommendation, confidence, components, reasons, explanation)

        return {
            "date": target,
            "total_score": round(total, 1),
            "recommendation": recommendation,
            "confidence": round(confidence, 1),
            "components": components,
            "top_reasons": reasons,
            "ai_explanation": explanation,
        }

    def _score_exchange_rate(self, target: date) -> float:
        """Higher score = EUR buys more ARS relative to trend (good time to exchange)."""
        stmt = (
            select(ExchangeRate)
            .where(ExchangeRate.pair == "EUR/ARS")
            .order_by(ExchangeRate.date.desc())
            .limit(30)
        )
        rates = self.db.execute(stmt).scalars().all()
        if len(rates) < 2:
            return 50.0

        current = rates[0].rate
        avg_30d = sum(r.rate for r in rates) / len(rates)
        avg_7d = sum(r.rate for r in rates[:7]) / min(7, len(rates))

        premium_vs_avg = (current - avg_30d) / avg_30d * 100
        momentum = (current - avg_7d) / avg_7d * 100

        score = 50 + premium_vs_avg * 3 + momentum * 2

        forecast_stmt = (
            select(Forecast)
            .where(
                Forecast.metric == "EUR/ARS",
                Forecast.model == "ensemble",
                Forecast.horizon_days == 30,
            )
            .order_by(Forecast.forecast_date.desc())
            .limit(1)
        )
        forecast = self.db.execute(forecast_stmt).scalar_one_or_none()
        if forecast and forecast.predicted_value > current:
            score += 10

        return max(0, min(100, score))

    def _score_inflation_trend(self, target: date) -> float:
        stmt = (
            select(InflationData)
            .where(InflationData.metric_type == "monthly")
            .order_by(InflationData.date.desc())
            .limit(6)
        )
        data = self.db.execute(stmt).scalars().all()
        if not data:
            return 50.0

        current = data[0].value
        if len(data) >= 3:
            prev_avg = sum(d.value for d in data[1:4]) / min(3, len(data) - 1)
            trend = current - prev_avg
        else:
            trend = 0

        if trend < -0.5:
            score = 75
        elif trend < 0:
            score = 65
        elif trend < 0.5:
            score = 50
        elif trend < 1.0:
            score = 35
        else:
            score = 20

        return float(score)

    def _score_expected_inflation(self, target: date) -> float:
        stmt = (
            select(InflationExpectation)
            .order_by(InflationExpectation.date.desc(), InflationExpectation.horizon_months)
        )
        expectations = self.db.execute(stmt).scalars().all()
        if not expectations:
            return 50.0

        latest_date = expectations[0].date
        horizons = [e for e in expectations if e.date == latest_date]
        avg_expected = sum(e.value for e in horizons) / len(horizons) if horizons else 3.0

        if avg_expected < 2.0:
            return 80.0
        if avg_expected < 3.0:
            return 65.0
        if avg_expected < 4.0:
            return 50.0
        if avg_expected < 5.0:
            return 35.0
        return 20.0

    def _score_country_risk(self, target: date) -> float:
        stmt = select(CountryRisk).order_by(CountryRisk.date.desc()).limit(10)
        risks = self.db.execute(stmt).scalars().all()
        if not risks:
            return 50.0

        current = risks[0].country_risk_points
        if len(risks) >= 2:
            prev = risks[1].country_risk_points
            change = current - prev
        else:
            change = 0

        base = 70 - (current - 1000) / 50
        base -= change * 0.5
        return max(0, min(100, base))

    def _score_reserves(self, target: date) -> float:
        stmt = select(CentralBankReserves).order_by(CentralBankReserves.date.desc()).limit(5)
        reserves = self.db.execute(stmt).scalars().all()
        if not reserves:
            return 50.0

        current = reserves[0]
        monthly_var = current.monthly_variation_pct or 0
        net_billions = current.net_reserves_usd / 1e9

        score = 50
        if net_billions > 20:
            score += 15
        elif net_billions > 15:
            score += 5
        elif net_billions < 10:
            score -= 20

        score += monthly_var * 2
        return max(0, min(100, score))

    def _score_political_risk(self, target: date) -> float:
        stmt = (
            select(NewsSentimentDaily)
            .order_by(NewsSentimentDaily.date.desc())
            .limit(1)
        )
        sentiment = self.db.execute(stmt).scalar_one_or_none()
        if not sentiment:
            return 50.0

        return max(0, min(100, 100 - sentiment.political_risk_score))

    def _score_market_sentiment(self, target: date) -> float:
        stmt = (
            select(NewsSentimentDaily)
            .order_by(NewsSentimentDaily.date.desc())
            .limit(1)
        )
        news = self.db.execute(stmt).scalar_one_or_none()

        merval_stmt = select(MervalIndex).order_by(MervalIndex.date.desc()).limit(5)
        merval_data = self.db.execute(merval_stmt).scalars().all()

        score = 50.0
        if news:
            score += news.sentiment_score * 0.3

        if merval_data and len(merval_data) >= 2:
            change = merval_data[0].daily_change_pct or 0
            if change > 2:
                score += 10
            elif change < -2:
                score -= 10

        return max(0, min(100, score))

    def _get_recommendation(self, score: float) -> str:
        if score >= 90:
            return RecommendationType.STRONG_BUY.value
        if score >= 75:
            return RecommendationType.BUY.value
        if score >= 60:
            return RecommendationType.PARTIAL.value
        if score >= 40:
            return RecommendationType.WAIT.value
        return RecommendationType.STRONG_WAIT.value

    def _compute_confidence(self, components: dict) -> float:
        values = list(components.values())
        std = (sum((v - 50) ** 2 for v in values) / len(values)) ** 0.5
        agreement = max(0, 100 - std)
        data_quality = min(100, 60 + len([v for v in values if v != 50]) * 5)
        return (agreement * 0.6 + data_quality * 0.4)

    def _generate_reasons(self, components: dict, total: float) -> list[str]:
        labeled = {
            "exchange_rate": "Exchange Rate Trend",
            "inflation_trend": "Inflation Trend",
            "expected_inflation": "Expected Inflation",
            "country_risk": "Country Risk",
            "reserves": "Central Bank Reserves",
            "political_risk": "Political Risk",
            "market_sentiment": "Market Sentiment",
        }
        sorted_components = sorted(components.items(), key=lambda x: abs(x[1] - 50), reverse=True)
        reasons = []
        for key, score in sorted_components[:3]:
            label = labeled[key]
            if score > 60:
                reasons.append(f"{label} is favorable (score: {score:.0f}/100)")
            elif score < 40:
                reasons.append(f"{label} is unfavorable (score: {score:.0f}/100)")
            else:
                reasons.append(f"{label} is neutral (score: {score:.0f}/100)")
        return reasons

    def _generate_explanation(
        self, components: dict, total: float, recommendation: str, target: date
    ) -> str:
        parts = [
            f"On {target.strftime('%B %d, %Y')}, the Argentina FX Intelligence system "
            f"assigns a score of {total:.0f}/100, recommending: {recommendation}.",
        ]

        if components["exchange_rate"] > 65:
            parts.append(
                "The EUR/ARS rate appears elevated relative to recent trends, "
                "suggesting favorable purchasing power for exchanging now."
            )
        elif components["exchange_rate"] < 35:
            parts.append(
                "The EUR/ARS rate is below recent averages; waiting may yield better rates."
            )

        if components["inflation_trend"] > 60:
            parts.append("Inflation momentum is moderating, supporting peso stability.")
        elif components["inflation_trend"] < 40:
            parts.append("Rising inflation erodes peso purchasing power; caution is advised.")

        if components["expected_inflation"] < 40:
            parts.append(
                "REM inflation expectations remain elevated, increasing devaluation risk."
            )

        if components["country_risk"] < 40:
            parts.append("Elevated country risk signals market stress and potential volatility.")
        elif components["country_risk"] > 65:
            parts.append("Country risk has improved, reflecting better market confidence.")

        if components["reserves"] > 65:
            parts.append("BCRA reserves are stable, reducing immediate devaluation pressure.")
        elif components["reserves"] < 35:
            parts.append("Declining central bank reserves increase devaluation risk.")

        if components["political_risk"] < 40:
            parts.append("Recent political developments increase uncertainty for the peso.")

        if components["market_sentiment"] > 60:
            parts.append("News sentiment and market indicators are broadly positive for the peso.")
        elif components["market_sentiment"] < 40:
            parts.append("Negative news flow weighs on peso outlook.")

        return " ".join(parts)

    def _save_score(
        self,
        target: date,
        total: float,
        recommendation: str,
        confidence: float,
        components: dict,
        reasons: list[str],
        explanation: str,
    ) -> None:
        stmt = insert(DailyScore).values(
            date=target,
            total_score=total,
            recommendation=recommendation,
            confidence=confidence,
            exchange_rate_score=components["exchange_rate"],
            inflation_trend_score=components["inflation_trend"],
            expected_inflation_score=components["expected_inflation"],
            country_risk_score=components["country_risk"],
            reserves_score=components["reserves"],
            political_risk_score=components["political_risk"],
            market_sentiment_score=components["market_sentiment"],
            top_reasons=json.dumps(reasons),
            ai_explanation=explanation,
            created_at=datetime.utcnow(),
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=["date"],
            set_={
                "total_score": total,
                "recommendation": recommendation,
                "confidence": confidence,
                "exchange_rate_score": components["exchange_rate"],
                "inflation_trend_score": components["inflation_trend"],
                "expected_inflation_score": components["expected_inflation"],
                "country_risk_score": components["country_risk"],
                "reserves_score": components["reserves"],
                "political_risk_score": components["political_risk"],
                "market_sentiment_score": components["market_sentiment"],
                "top_reasons": json.dumps(reasons),
                "ai_explanation": explanation,
                "created_at": datetime.utcnow(),
            },
        )
        self.db.execute(stmt)
        self.db.commit()
