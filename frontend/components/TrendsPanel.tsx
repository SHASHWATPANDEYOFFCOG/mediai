"use client";

import { useEffect, useState } from "react";
import { getTrends } from "@/lib/api";
import type { AnalyteTrend, TrendDirection, TrendsResult } from "@/lib/types";

// Phase 4: longitudinal trends for a patient. Each analyte shows a mini sparkline + a direction
// judged against the normal band (improving = toward range). Only rendered when the report is
// linked to a patient_id with history.
export default function TrendsPanel({ patientId }: { patientId: string }) {
  const [data, setData] = useState<TrendsResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getTrends(patientId)
      .then(setData)
      .catch((e) => setError(e instanceof Error ? e.message : "No trends"));
  }, [patientId]);

  if (error) return null; // nothing to show if the patient has no history
  if (!data) return null;
  if (data.n_reports < 2) return null; // trends need at least two reports

  return (
    <section className="rounded-xl border border-cyan-200 bg-cyan-50/40 p-5 dark:border-cyan-900/60 dark:bg-cyan-950/20">
      <h2 className="flex items-center gap-2 text-lg font-semibold">
        <span>📈</span> Trends over time
        <span className="text-xs font-normal text-slate-500">
          {data.n_reports} reports · {data.date_range.join(" → ")}
        </span>
      </h2>
      <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">{data.summary}</p>

      <div className="mt-3 grid gap-3 sm:grid-cols-2">
        {data.analytes.map((a) => (
          <TrendRow key={a.analyte} trend={a} />
        ))}
      </div>
    </section>
  );
}

const DIR_STYLE: Record<TrendDirection, { label: string; cls: string }> = {
  worsening: { label: "worsening", cls: "text-red-600 dark:text-red-400" },
  improving: { label: "improving", cls: "text-green-600 dark:text-green-400" },
  stable: { label: "stable", cls: "text-slate-500" },
  normal: { label: "normal", cls: "text-green-600 dark:text-green-400" },
  unknown: { label: "—", cls: "text-slate-400" },
};

function TrendRow({ trend }: { trend: AnalyteTrend }) {
  const dir = DIR_STYLE[trend.direction];
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-3 dark:border-slate-800 dark:bg-slate-900">
      <div className="flex items-center justify-between">
        <span className="text-sm font-medium">{trend.display_name}</span>
        <span className={`text-xs font-medium ${dir.cls}`}>{dir.label}</span>
      </div>
      <div className="mt-1 flex items-center gap-3">
        <Sparkline points={trend.points.map((p) => p.value)} />
        <span className="text-xs tabular-nums text-slate-500">
          {trend.first_value} → {trend.latest_value} {trend.unit}
        </span>
      </div>
    </div>
  );
}

function Sparkline({ points }: { points: number[] }) {
  const w = 80;
  const h = 24;
  if (points.length < 2) return <svg width={w} height={h} />;
  const min = Math.min(...points);
  const max = Math.max(...points);
  const span = max - min || 1;
  const step = w / (points.length - 1);
  const d = points
    .map((v, i) => `${i === 0 ? "M" : "L"} ${(i * step).toFixed(1)} ${(h - ((v - min) / span) * h).toFixed(1)}`)
    .join(" ");
  return (
    <svg width={w} height={h} className="overflow-visible">
      <path d={d} fill="none" stroke="currentColor" strokeWidth={1.5} className="text-cyan-500" />
    </svg>
  );
}
