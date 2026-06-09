"use client";

import { useState } from "react";
import { runSimulation, type SimulationResult } from "@/lib/api";

export default function SimulationTool() {
  const [salary, setSalary] = useState(3000);
  const [months, setMonths] = useState(12);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<SimulationResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleSimulate = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await runSimulation(salary, months);
      setResult(data);
    } catch {
      setError("Simulation failed. Ensure the backend is running.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="glass-card p-6">
      <h2 className="text-xl font-semibold mb-2">Purchasing Power Simulator</h2>
      <p className="text-white/50 text-sm mb-6">
        Compare exchange strategies for your EUR salary over time.
      </p>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
        <div>
          <label className="block text-sm text-white/50 mb-1">Monthly Salary (EUR)</label>
          <input
            type="number"
            value={salary}
            onChange={(e) => setSalary(Number(e.target.value))}
            className="w-full bg-white/5 border border-white/10 rounded-lg px-4 py-2 text-white"
            min={100}
          />
        </div>
        <div>
          <label className="block text-sm text-white/50 mb-1">Months</label>
          <input
            type="number"
            value={months}
            onChange={(e) => setMonths(Number(e.target.value))}
            className="w-full bg-white/5 border border-white/10 rounded-lg px-4 py-2 text-white"
            min={1}
            max={60}
          />
        </div>
        <div className="flex items-end">
          <button
            onClick={handleSimulate}
            disabled={loading}
            className="w-full bg-argentina-sky hover:bg-argentina-sky/80 text-argentina-blue font-semibold py-2 px-4 rounded-lg transition disabled:opacity-50"
          >
            {loading ? "Simulating..." : "Run Simulation"}
          </button>
        </div>
      </div>

      {error && <p className="text-red-400 text-sm mb-4">{error}</p>}

      {result && (
        <div>
          <p className="text-sm text-emerald-400 mb-4">{result.recommendation}</p>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-white/50 border-b border-white/10">
                  <th className="text-left py-2 px-3">Strategy</th>
                  <th className="text-right py-2 px-3">Total ARS</th>
                  <th className="text-right py-2 px-3">Avg Rate</th>
                  <th className="text-right py-2 px-3">vs Immediate</th>
                </tr>
              </thead>
              <tbody>
                {result.strategies.map((s) => (
                  <tr
                    key={s.strategy}
                    className={`border-b border-white/5 ${
                      s.strategy === result.best_strategy ? "bg-emerald-500/10" : ""
                    }`}
                  >
                    <td className="py-3 px-3 font-medium">
                      {s.strategy}
                      {s.strategy === result.best_strategy && (
                        <span className="ml-2 text-xs text-emerald-400">Best</span>
                      )}
                    </td>
                    <td className="text-right py-3 px-3">
                      {s.total_ars_received.toLocaleString("es-AR", { maximumFractionDigits: 0 })}
                    </td>
                    <td className="text-right py-3 px-3">
                      {s.avg_effective_rate.toLocaleString("es-AR", { maximumFractionDigits: 0 })}
                    </td>
                    <td
                      className={`text-right py-3 px-3 ${
                        s.gain_vs_immediate_pct > 0
                          ? "text-emerald-400"
                          : s.gain_vs_immediate_pct < 0
                          ? "text-red-400"
                          : ""
                      }`}
                    >
                      {s.gain_vs_immediate_pct > 0 ? "+" : ""}
                      {s.gain_vs_immediate_pct.toFixed(1)}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
