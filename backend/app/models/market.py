from datetime import date, datetime

from sqlalchemy import Date, DateTime, Float, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class MervalIndex(Base):
    __tablename__ = "merval_index"
    __table_args__ = (UniqueConstraint("date", name="uq_merval_date"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    daily_change_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    source: Mapped[str] = mapped_column(String(50), default="yahoo")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class SovereignBond(Base):
    __tablename__ = "sovereign_bonds"
    __table_args__ = (UniqueConstraint("date", "ticker", name="uq_bond_date_ticker"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    ticker: Mapped[str] = mapped_column(String(20), nullable=False)
    price: Mapped[float] = mapped_column(Float, nullable=False)
    yield_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    source: Mapped[str] = mapped_column(String(50), default="bcra")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class CountryRisk(Base):
    __tablename__ = "country_risk"
    __table_args__ = (UniqueConstraint("date", name="uq_country_risk_date"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    embi_argentina: Mapped[float] = mapped_column(Float, nullable=False)
    country_risk_points: Mapped[float] = mapped_column(Float, nullable=False)
    source: Mapped[str] = mapped_column(String(50), default="riesgopais")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
