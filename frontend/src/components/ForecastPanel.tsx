"use client";

import type { ForecastHorizon } from "@/lib/api";

interface ForecastPanelProps {
  forecasts: ForecastHorizon[];
}

export default function ForecastPanel({ forecasts }: ForecastPanelProps) {
  return (
    <div className="glass-card p-6">
      <h2 className="text-xl font-semibold mb-6">Forecasts</h2>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {forecasts.map((f) => (
          <div key={f.horizon_days} className="bg-white/5 rounded-xl p-5 border border-white/10">
            <p className="text-sm text-argentina-sky font-medium mb-3">{f.horizon_days} Days</p>
            <div className="space-y-2">
              {f.eur_ars != null && (
                <div className="flex justify-between">
                  <span className="text-white/50 text-sm">EUR/ARS</span>
                  <span className="font-semibold">{f.eur_ars.toLocaleString("es-AR", { maximumFractionDigits: 0 })}</span>
                </div>
              )}
              {f.inflation_pct != null && (
                <div className="flex justify-between">
                  <span className="text-white/50 text-sm">Inflation</span>
                  <span className="font-semibold">{f.inflation_pct.toFixed(1)}%</span>
                </div>
              )}
              {f.country_risk != null && (
                <div className="flex justify-between">
                  <span className="text-white/50 text-sm">Country Risk</span>
                  <span className="font-semibold">{f.country_risk.toLocaleString("es-AR", { maximumFractionDigits: 0 })} bps</span>
                </div>
              )}
            </div>
            <p className="text-xs text-white/30 mt-3">Model: {f.model_used}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
