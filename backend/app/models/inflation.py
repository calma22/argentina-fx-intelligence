from datetime import date, datetime

from sqlalchemy import Date, DateTime, Float, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class InflationData(Base):
    __tablename__ = "inflation_data"
    __table_args__ = (UniqueConstraint("date", "metric_type", "source", name="uq_inflation"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    metric_type: Mapped[str] = mapped_column(String(50), nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    source: Mapped[str] = mapped_column(String(50), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class InflationExpectation(Base):
    __tablename__ = "inflation_expectations"
    __table_args__ = (UniqueConstraint("date", "horizon_months", name="uq_inflation_expectation"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    horizon_months: Mapped[int] = mapped_column(nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    source: Mapped[str] = mapped_column(String(50), default="BCRA_REM")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
