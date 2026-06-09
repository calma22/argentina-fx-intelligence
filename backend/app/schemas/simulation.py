from pydantic import BaseModel, Field


class SimulationRequest(BaseModel):
    monthly_salary_eur: float = Field(gt=0, description="Monthly salary in EUR")
    months: int = Field(default=12, ge=1, le=60, description="Simulation period in months")


class StrategyResult(BaseModel):
    strategy: str
    total_ars_received: float
    avg_effective_rate: float
    purchasing_power_index: float
    gain_vs_immediate_pct: float


class SimulationResponse(BaseModel):
    monthly_salary_eur: float
    months_simulated: int
    strategies: list[StrategyResult]
    best_strategy: str
    recommendation: str
