"use client";

interface AIExplanationProps {
  explanation: string;
  topReasons: string[];
}

export default function AIExplanation({ explanation, topReasons }: AIExplanationProps) {
  return (
    <div className="glass-card p-6">
      <h2 className="text-xl font-semibold mb-4">AI Analysis</h2>
      <p className="text-white/80 leading-relaxed mb-6">{explanation}</p>
      <h3 className="text-sm font-medium text-white/50 uppercase tracking-wider mb-3">Top Reasons</h3>
      <ul className="space-y-2">
        {topReasons.map((reason, i) => (
          <li key={i} className="flex items-start gap-3">
            <span className="flex-shrink-0 w-6 h-6 rounded-full bg-argentina-sky/20 text-argentina-sky text-sm flex items-center justify-center">
              {i + 1}
            </span>
            <span className="text-white/70">{reason}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
