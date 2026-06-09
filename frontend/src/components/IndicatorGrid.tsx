"use client";

import clsx from "clsx";
import type { IndicatorCard } from "@/lib/api";

interface IndicatorGridProps {
  indicators: IndicatorCard[];
}

function trendIcon(trend: string): string {
  if (trend === "up") return "↑";
  if (trend === "down") return "↓";
  return "→";
}

function scoreBarColor(score: number): string {
  if (score >= 65) return "bg-emerald-500";
  if (score >= 40) return "bg-amber-500";
  return "bg-red-500";
}

export default function IndicatorGrid({ indicators }: IndicatorGridProps) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      {indicators.map((ind) => (
        <div key={ind.name} className="glass-card p-5">
          <div className="flex justify-between items-start mb-3">
            <h3 className="font-medium text-white/90">{ind.name}</h3>
            <span
              className={clsx(
                "text-sm",
                ind.trend === "up" ? "text-emerald-400" : ind.trend === "down" ? "text-red-400" : "text-white/50"
              )}
            >
              {trendIcon(ind.trend)}
            </span>
          </div>
          <p className="text-2xl font-bold mb-2">{ind.value}</p>
          <div className="w-full h-2 bg-white/10 rounded-full mb-2">
            <div
              className={clsx("h-2 rounded-full transition-all", scoreBarColor(ind.score))}
              style={{ width: `${ind.score}%` }}
            />
          </div>
          <p className="text-xs text-white/40">{ind.description}</p>
        </div>
      ))}
    </div>
  );
}
