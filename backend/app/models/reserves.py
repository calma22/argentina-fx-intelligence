from datetime import date, datetime

from sqlalchemy import Date, DateTime, Float, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class CentralBankReserves(Base):
    __tablename__ = "central_bank_reserves"
    __table_args__ = (UniqueConstraint("date", name="uq_reserves_date"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    gross_reserves_usd: Mapped[float] = mapped_column(Float, nullable=False)
    net_reserves_usd: Mapped[float] = mapped_column(Float, nullable=False)
    monthly_variation_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    source: Mapped[str] = mapped_column(default="bcra")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
