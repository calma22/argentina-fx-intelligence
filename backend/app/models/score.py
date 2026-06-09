from datetime import date, datetime

from sqlalchemy import Date, DateTime, Float, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class DailyScore(Base):
    __tablename__ = "daily_scores"
    __table_args__ = (UniqueConstraint("date", name="uq_daily_score_date"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    total_score: Mapped[float] = mapped_column(Float, nullable=False)
    recommendation: Mapped[str] = mapped_column(String(30), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)

    exchange_rate_score: Mapped[float] = mapped_column(Float, nullable=False)
    inflation_trend_score: Mapped[float] = mapped_column(Float, nullable=False)
    expected_inflation_score: Mapped[float] = mapped_column(Float, nullable=False)
    country_risk_score: Mapped[float] = mapped_column(Float, nullable=False)
    reserves_score: Mapped[float] = mapped_column(Float, nullable=False)
    political_risk_score: Mapped[float] = mapped_column(Float, nullable=False)
    market_sentiment_score: Mapped[float] = mapped_column(Float, nullable=False)

    top_reasons: Mapped[str | None] = mapped_column(Text, nullable=True)
    ai_explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
