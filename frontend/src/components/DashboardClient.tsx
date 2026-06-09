"use client";

import { useState } from "react";
import { triggerPipeline } from "@/lib/api";

export default function DashboardClient() {
  const [loading, setLoading] = useState(false);

  const handleRefresh = async () => {
    setLoading(true);
    try {
      await triggerPipeline();
      setTimeout(() => window.location.reload(), 3000);
    } catch {
      alert("Failed to trigger pipeline. Is the backend running?");
    } finally {
      setLoading(false);
    }
  };

  return (
    <button
      onClick={handleRefresh}
      disabled={loading}
      className="text-sm bg-white/10 hover:bg-white/20 px-4 py-2 rounded-lg transition disabled:opacity-50"
    >
      {loading ? "Updating..." : "Refresh Data"}
    </button>
  );
}
