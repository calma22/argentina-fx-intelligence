"use client";

import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import type { ScoreHistory } from "@/lib/api";

interface ScoreHistoryChartProps {
  history: ScoreHistory[];
}

export default function ScoreHistoryChart({ history }: ScoreHistoryChartProps) {
  const data = history.map((h) => ({
    date: new Date(h.date).toLocaleDateString("en-GB", { month: "short", day: "numeric" }),
    score: h.score,
  }));

  return (
    <div className="glass-card p-6">
      <h2 className="text-xl font-semibold mb-4">Score History</h2>
      <ResponsiveContainer width="100%" height={250}>
        <LineChart data={data}>
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
          <XAxis dataKey="date" stroke="rgba(255,255,255,0.4)" fontSize={12} />
          <YAxis domain={[0, 100]} stroke="rgba(255,255,255,0.4)" fontSize={12} />
          <Tooltip
            contentStyle={{
              backgroundColor: "#111827",
              border: "1px solid rgba(255,255,255,0.1)",
              borderRadius: "8px",
            }}
          />
          <Line
            type="monotone"
            dataKey="score"
            stroke="#74ACDF"
            strokeWidth={2}
            dot={{ fill: "#F6B40E", r: 3 }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
