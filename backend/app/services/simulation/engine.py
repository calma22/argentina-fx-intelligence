from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.exchange_rate import ExchangeRate
from app.models.score import DailyScore
from app.schemas.simulation import SimulationRequest, SimulationResponse, StrategyResult


class SimulationEngine:
    def __init__(self, db: Session):
        self.db = db

    def run(self, request: SimulationRequest) -> SimulationResponse:
        rates = self._load_rates(request.months)
        scores = self._load_scores(request.months)

        if not rates:
            rates = self._synthetic_rates(request.months)

        strategies = [
            self._strategy_immediate(request.monthly_salary_eur, rates, request.months),
            self._strategy_weekly(request.monthly_salary_eur, rates, request.months),
            self._strategy_monthly(request.monthly_salary_eur, rates, request.months),
            self._strategy_ai(request.monthly_salary_eur, rates, scores, request.months),
        ]

        immediate_ppi = strategies[0].purchasing_power_index
        for s in strategies:
            s.gain_vs_immediate_pct = (
                (s.purchasing_power_index - immediate_ppi) / immediate_ppi * 100
                if immediate_ppi else 0
            )

        best = max(strategies, key=lambda s: s.purchasing_power_index)
        recommendation = (
            f"Based on {request.months} months of historical data, "
            f"'{best.strategy}' would have maximized purchasing power "
            f"with a {best.gain_vs_immediate_pct:+.1f}% gain vs immediate exchange."
        )

        return SimulationResponse(
            monthly_salary_eur=request.monthly_salary_eur,
            months_simulated=request.months,
            strategies=strategies,
            best_strategy=best.strategy,
            recommendation=recommendation,
        )

    def _load_rates(self, months: int) -> list[tuple[date, float]]:
        cutoff = date.today() - timedelta(days=months * 30)
        stmt = (
            select(ExchangeRate)
            .where(ExchangeRate.pair == "EUR/ARS", ExchangeRate.date >= cutoff)
            .order_by(ExchangeRate.date)
        )
        rows = self.db.execute(stmt).scalars().all()
        return [(r.date, r.rate) for r in rows]

    def _load_scores(self, months: int) -> dict[date, float]:
        cutoff = date.today() - timedelta(days=months * 30)
        stmt = (
            select(DailyScore)
            .where(DailyScore.date >= cutoff)
            .order_by(DailyScore.date)
        )
        rows = self.db.execute(stmt).scalars().all()
        return {s.date: s.total_score for s in rows}

    def _synthetic_rates(self, months: int) -> list[tuple[date, float]]:
        base = 1050.0
        rates = []
        for i in range(months * 30):
            d = date.today() - timedelta(days=months * 30 - i)
            rate = base * (1.003 ** i)
            rates.append((d, rate))
        return rates

    def _strategy_immediate(
        self, salary: float, rates: list[tuple[date, float]], months: int
    ) -> StrategyResult:
        if not rates:
            return StrategyResult(
                strategy="Immediate",
                total_ars_received=0,
                avg_effective_rate=0,
                purchasing_power_index=0,
                gain_vs_immediate_pct=0,
            )
        rate = rates[0][1]
        total_eur = salary * months
        total_ars = total_eur * rate
        return StrategyResult(
            strategy="Immediate",
            total_ars_received=total_ars,
            avg_effective_rate=rate,
            purchasing_power_index=total_ars,
            gain_vs_immediate_pct=0,
        )

    def _strategy_weekly(
        self, salary: float, rates: list[tuple[date, float]], months: int
    ) -> StrategyResult:
        weekly_eur = salary / 4
        total_ars = 0.0
        weeks = months * 4
        rate_map = {d: r for d, r in rates}

        for w in range(weeks):
            target = date.today() - timedelta(days=(months * 30) - w * 7)
            rate = self._nearest_rate(rate_map, target, rates)
            total_ars += weekly_eur * rate

        avg_rate = total_ars / (salary * months) if salary * months else 0
        return StrategyResult(
            strategy="Weekly",
            total_ars_received=total_ars,
            avg_effective_rate=avg_rate,
            purchasing_power_index=total_ars,
            gain_vs_immediate_pct=0,
        )

    def _strategy_monthly(
        self, salary: float, rates: list[tuple[date, float]], months: int
    ) -> StrategyResult:
        total_ars = 0.0
        rate_map = {d: r for d, r in rates}

        for m in range(months):
            target = date.today() - timedelta(days=(months - m) * 30)
            rate = self._nearest_rate(rate_map, target, rates)
            total_ars += salary * rate

        avg_rate = total_ars / (salary * months) if salary * months else 0
        return StrategyResult(
            strategy="Monthly",
            total_ars_received=total_ars,
            avg_effective_rate=avg_rate,
            purchasing_power_index=total_ars,
            gain_vs_immediate_pct=0,
        )

    def _strategy_ai(
        self,
        salary: float,
        rates: list[tuple[date, float]],
        scores: dict[date, float],
        months: int,
    ) -> StrategyResult:
        total_ars = 0.0
        accumulated_eur = 0.0
        rate_map = {d: r for d, r in rates}

        for d, rate in rates:
            accumulated_eur += salary / 30
            score = scores.get(d, 50)
            if score >= 75:
                exchange_pct = 1.0
            elif score >= 60:
                exchange_pct = 0.5
            elif score >= 40:
                exchange_pct = 0.2
            else:
                exchange_pct = 0.0

            exchanged = accumulated_eur * exchange_pct
            total_ars += exchanged * rate
            accumulated_eur -= exchanged

        if accumulated_eur > 0 and rates:
            total_ars += accumulated_eur * rates[-1][1]

        total_eur = salary * months
        avg_rate = total_ars / total_eur if total_eur else 0
        return StrategyResult(
            strategy="AI Recommendations",
            total_ars_received=total_ars,
            avg_effective_rate=avg_rate,
            purchasing_power_index=total_ars,
            gain_vs_immediate_pct=0,
        )

    def _nearest_rate(
        self, rate_map: dict[date, float], target: date, rates: list[tuple[date, float]]
    ) -> float:
        if target in rate_map:
            return rate_map[target]
        closest = min(rates, key=lambda x: abs((x[0] - target).days))
        return closest[1]
