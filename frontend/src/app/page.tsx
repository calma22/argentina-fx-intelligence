import ScoreCard from "@/components/ScoreCard";
import IndicatorGrid from "@/components/IndicatorGrid";
import ForecastPanel from "@/components/ForecastPanel";
import AIExplanation from "@/components/AIExplanation";
import ScoreHistoryChart from "@/components/ScoreHistoryChart";
import SimulationTool from "@/components/SimulationTool";
import { fetchDashboard, fetchScoreHistory } from "@/lib/api";
import DashboardClient from "@/components/DashboardClient";

export const dynamic = "force-dynamic";

export default async function Home() {
  let dashboard = null;
  let history: Awaited<ReturnType<typeof fetchScoreHistory>> = [];
  let error: string | null = null;

  try {
    dashboard = await fetchDashboard();
    history = await fetchScoreHistory(30);
  } catch {
    error = "Unable to load dashboard. Start the backend and run the daily pipeline.";
  }

  return (
    <main className="min-h-screen">
      <header className="border-b border-white/10 bg-black/20 backdrop-blur-sm sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-argentina-sky to-argentina-gold flex items-center justify-center text-argentina-blue font-bold text-lg">
              AR
            </div>
            <div>
              <h1 className="text-lg font-bold">Argentina FX Intelligence</h1>
              <p className="text-xs text-white/50">EUR → ARS Decision Engine</p>
            </div>
          </div>
          <DashboardClient />
        </div>
      </header>

      <div className="max-w-7xl mx-auto px-4 py-8 space-y-8">
        {error && (
          <div className="glass-card p-6 text-center">
            <p className="text-amber-400 mb-4">{error}</p>
            <p className="text-white/50 text-sm">
              Run: <code className="bg-white/10 px-2 py-1 rounded">docker compose up</code> then{" "}
              <code className="bg-white/10 px-2 py-1 rounded">POST /api/v1/pipeline/run</code>
            </p>
          </div>
        )}

        {dashboard && (
          <>
            <ScoreCard
              score={dashboard.score}
              recommendation={dashboard.recommendation}
              confidence={dashboard.confidence}
              eurArsRate={dashboard.eur_ars_rate}
              date={dashboard.date}
            />

            <section>
              <h2 className="text-xl font-semibold mb-4">Indicators</h2>
              <IndicatorGrid indicators={dashboard.indicators} />
            </section>

            <ForecastPanel forecasts={dashboard.forecasts} />

            <AIExplanation
              explanation={dashboard.ai_explanation}
              topReasons={dashboard.top_reasons}
            />

            {history.length > 0 && <ScoreHistoryChart history={history} />}
          </>
        )}

        <SimulationTool />
      </div>

      <footer className="border-t border-white/10 mt-12 py-6 text-center text-white/30 text-sm">
        Argentina FX Intelligence &mdash; Not financial advice. For informational purposes only.
      </footer>
    </main>
  );
}
