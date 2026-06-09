import json
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db_session
from app.models.exchange_rate import ExchangeRate
from app.models.forecast import Forecast
from app.models.score import DailyScore
from app.schemas.dashboard import DashboardResponse, ForecastHorizon, IndicatorCard, RecommendationType
from app.services.pipeline import DailyPipeline

router = APIRouter(prefix="/api/v1", tags=["Dashboard"])


@router.get("/dashboard", response_model=DashboardResponse)
def get_dashboard(db: Session = Depends(get_db_session)):
    stmt = select(DailyScore).order_by(DailyScore.date.desc()).limit(1)
    score = db.execute(stmt).scalar_one_or_none()

    if not score:
        try:
            DailyPipeline(db).run()
            score = db.execute(stmt).scalar_one_or_none()
        except Exception:
            pass

    if not score:
        raise HTTPException(status_code=404, detail="No score data available. Run /api/v1/pipeline/run first.")

    reasons = json.loads(score.top_reasons) if score.top_reasons else []

    indicators = [
        IndicatorCard(
            name="Inflation Trend",
            value=f"{score.inflation_trend_score:.0f}/100",
            score=score.inflation_trend_score,
            trend="up" if score.inflation_trend_score > 55 else "down" if score.inflation_trend_score < 45 else "stable",
            description="Monthly inflation momentum vs recent average",
        ),
        IndicatorCard(
            name="Expected Inflation",
            value=f"{score.expected_inflation_score:.0f}/100",
            score=score.expected_inflation_score,
            trend="up" if score.expected_inflation_score > 55 else "down",
            description="BCRA REM inflation expectations",
        ),
        IndicatorCard(
            name="Country Risk",
            value=f"{score.country_risk_score:.0f}/100",
            score=score.country_risk_score,
            trend="down" if score.country_risk_score < 45 else "up",
            description="EMBI Argentina and sovereign risk spread",
        ),
        IndicatorCard(
            name="Merval Trend",
            value=f"{score.market_sentiment_score:.0f}/100",
            score=score.market_sentiment_score,
            trend="up" if score.market_sentiment_score > 55 else "down",
            description="Equity market and news sentiment",
        ),
        IndicatorCard(
            name="Reserves",
            value=f"{score.reserves_score:.0f}/100",
            score=score.reserves_score,
            trend="up" if score.reserves_score > 55 else "down",
            description="BCRA net and gross international reserves",
        ),
        IndicatorCard(
            name="Political Risk",
            value=f"{score.political_risk_score:.0f}/100",
            score=score.political_risk_score,
            trend="down" if score.political_risk_score < 45 else "stable",
            description="Political events and regulatory changes",
        ),
    ]

    forecast_stmt = (
        select(Forecast)
        .where(Forecast.model == "ensemble", Forecast.forecast_date == score.date)
        .order_by(Forecast.horizon_days)
    )
    forecast_rows = db.execute(forecast_stmt).scalars().all()

    forecasts_by_horizon: dict[int, ForecastHorizon] = {}
    for f in forecast_rows:
        if f.horizon_days not in forecasts_by_horizon:
            forecasts_by_horizon[f.horizon_days] = ForecastHorizon(horizon_days=f.horizon_days)
        fh = forecasts_by_horizon[f.horizon_days]
        if f.metric == "EUR/ARS":
            fh.eur_ars = f.predicted_value
        elif f.metric == "inflation_monthly":
            fh.inflation_pct = f.predicted_value
        elif f.metric == "country_risk":
            fh.country_risk = f.predicted_value

    for horizon in [7, 30, 90]:
        if horizon not in forecasts_by_horizon:
            forecasts_by_horizon[horizon] = ForecastHorizon(horizon_days=horizon)

    eur_ars = _get_rate(db, "EUR/ARS", score.date)
    usd_ars = _get_rate(db, "USD/ARS", score.date)

    return DashboardResponse(
        date=score.date,
        score=score.total_score,
        recommendation=RecommendationType(score.recommendation),
        confidence=score.confidence,
        indicators=indicators,
        forecasts=sorted(forecasts_by_horizon.values(), key=lambda x: x.horizon_days),
        ai_explanation=score.ai_explanation or "",
        top_reasons=reasons,
        eur_ars_rate=eur_ars,
        usd_ars_rate=usd_ars,
    )


@router.get("/dashboard/history")
def get_score_history(days: int = 30, db: Session = Depends(get_db_session)):
    stmt = select(DailyScore).order_by(DailyScore.date.desc()).limit(days)
    scores = db.execute(stmt).scalars().all()
    return [
        {
            "date": s.date.isoformat(),
            "score": s.total_score,
            "recommendation": s.recommendation,
            "confidence": s.confidence,
        }
        for s in reversed(scores)
    ]


def _get_rate(db: Session, pair: str, target: date) -> float | None:
    stmt = (
        select(ExchangeRate)
        .where(ExchangeRate.pair == pair, ExchangeRate.date <= target)
        .order_by(ExchangeRate.date.desc())
        .limit(1)
    )
    row = db.execute(stmt).scalar_one_or_none()
    return row.rate if row else None
