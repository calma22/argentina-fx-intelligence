"use client";

import clsx from "clsx";

interface ScoreCardProps {
  score: number;
  recommendation: string;
  confidence: number;
  eurArsRate: number | null;
  date: string;
}

function getScoreColor(score: number): string {
  if (score >= 75) return "text-emerald-400";
  if (score >= 60) return "text-lime-400";
  if (score >= 40) return "text-amber-400";
  return "text-red-400";
}

function getRecommendationStyle(rec: string): string {
  if (rec.includes("IMMEDIATELY")) return "bg-emerald-500/20 text-emerald-300 border-emerald-500/40";
  if (rec.includes("BUY")) return "bg-lime-500/20 text-lime-300 border-lime-500/40";
  if (rec.includes("PARTIALLY")) return "bg-amber-500/20 text-amber-300 border-amber-500/40";
  if (rec.includes("STRONGLY")) return "bg-red-500/20 text-red-300 border-red-500/40";
  return "bg-slate-500/20 text-slate-300 border-slate-500/40";
}

export default function ScoreCard({
  score,
  recommendation,
  confidence,
  eurArsRate,
  date,
}: ScoreCardProps) {
  const circumference = 2 * Math.PI * 90;
  const offset = circumference - (score / 100) * circumference;

  return (
    <div className="glass-card p-8 flex flex-col lg:flex-row items-center gap-8">
      <div className="relative w-52 h-52">
        <svg className="w-full h-full -rotate-90" viewBox="0 0 200 200">
          <circle cx="100" cy="100" r="90" fill="none" stroke="rgba(255,255,255,0.1)" strokeWidth="12" />
          <circle
            cx="100"
            cy="100"
            r="90"
            fill="none"
            stroke="url(#scoreGradient)"
            strokeWidth="12"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            className="transition-all duration-1000"
          />
          <defs>
            <linearGradient id="scoreGradient" x1="0%" y1="0%" x2="100%" y2="0%">
              <stop offset="0%" stopColor="#74ACDF" />
              <stop offset="100%" stopColor="#F6B40E" />
            </linearGradient>
          </defs>
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className={clsx("text-5xl font-bold", getScoreColor(score))}>
            {Math.round(score)}
          </span>
          <span className="text-sm text-white/50">/ 100</span>
        </div>
      </div>

      <div className="flex-1 text-center lg:text-left">
        <p className="text-sm text-white/50 mb-1">
          {new Date(date).toLocaleDateString("en-GB", {
            weekday: "long",
            year: "numeric",
            month: "long",
            day: "numeric",
          })}
        </p>
        <h2 className="text-2xl font-semibold mb-4">Today&apos;s Score</h2>
        <div
          className={clsx(
            "inline-block px-6 py-3 rounded-xl border text-lg font-semibold mb-4",
            getRecommendationStyle(recommendation)
          )}
        >
          {recommendation}
        </div>
        <div className="flex flex-wrap gap-6 justify-center lg:justify-start">
          <div>
            <p className="text-sm text-white/50">Confidence</p>
            <p className="text-xl font-semibold">{confidence.toFixed(0)}%</p>
          </div>
          {eurArsRate && (
            <div>
              <p className="text-sm text-white/50">EUR/ARS</p>
              <p className="text-xl font-semibold">{eurArsRate.toLocaleString("es-AR")}</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
