const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export interface IndicatorCard {
  name: string;
  value: string;
  score: number;
  trend: string;
  description: string;
}

export interface ForecastHorizon {
  horizon_days: number;
  eur_ars: number | null;
  inflation_pct: number | null;
  country_risk: number | null;
  model_used: string;
}

export interface DashboardData {
  date: string;
  score: number;
  recommendation: string;
  confidence: number;
  indicators: IndicatorCard[];
  forecasts: ForecastHorizon[];
  ai_explanation: string;
  top_reasons: string[];
  eur_ars_rate: number | null;
  usd_ars_rate: number | null;
}

export interface StrategyResult {
  strategy: string;
  total_ars_received: number;
  avg_effective_rate: number;
  purchasing_power_index: number;
  gain_vs_immediate_pct: number;
}

export interface SimulationResult {
  monthly_salary_eur: number;
  months_simulated: number;
  strategies: StrategyResult[];
  best_strategy: string;
  recommendation: string;
}

export interface ScoreHistory {
  date: string;
  score: number;
  recommendation: string;
  confidence: number;
}

export async function fetchDashboard(): Promise<DashboardData> {
  const res = await fetch(`${API_URL}/api/v1/dashboard`, { cache: "no-store" });
  if (!res.ok) throw new Error("Failed to fetch dashboard");
  return res.json();
}

export async function fetchScoreHistory(days = 30): Promise<ScoreHistory[]> {
  const res = await fetch(`${API_URL}/api/v1/dashboard/history?days=${days}`, {
    cache: "no-store",
  });
  if (!res.ok) throw new Error("Failed to fetch history");
  return res.json();
}

export async function runSimulation(
  monthlySalaryEur: number,
  months: number
): Promise<SimulationResult> {
  const res = await fetch(`${API_URL}/api/v1/simulation`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ monthly_salary_eur: monthlySalaryEur, months }),
  });
  if (!res.ok) throw new Error("Simulation failed");
  return res.json();
}

export async function triggerPipeline(): Promise<void> {
  await fetch(`${API_URL}/api/v1/pipeline/run`, { method: "POST" });
}
