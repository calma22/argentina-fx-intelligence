from datetime import date
from enum import Enum

from pydantic import BaseModel, Field


class RecommendationType(str, Enum):
    STRONG_WAIT = "STRONGLY WAIT"
    WAIT = "WAIT"
    PARTIAL = "EXCHANGE PARTIALLY"
    BUY = "BUY PESOS"
    STRONG_BUY = "EXCHANGE IMMEDIATELY"


class IndicatorCard(BaseModel):
    name: str
    value: str
    score: float = Field(ge=0, le=100)
    trend: str
    description: str


class ForecastHorizon(BaseModel):
    horizon_days: int
    eur_ars: float | None = None
    inflation_pct: float | None = None
    country_risk: float | None = None
    model_used: str = "ensemble"


class DashboardResponse(BaseModel):
    date: date
    score: float = Field(ge=0, le=100)
    recommendation: RecommendationType
    confidence: float = Field(ge=0, le=100)
    indicators: list[IndicatorCard]
    forecasts: list[ForecastHorizon]
    ai_explanation: str
    top_reasons: list[str]
    eur_ars_rate: float | None = None
    usd_ars_rate: float | None = None
