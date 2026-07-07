"use client";

import { useEffect, useState } from "react";
import AssistantPanel from "@/components/AssistantPanel";
import ImagePanel from "@/components/ImagePanel";
import LabValueCard from "@/components/LabValueCard";
import RagQnA from "@/components/RagQnA";
import ReasoningPanel from "@/components/ReasoningPanel";
import Tabs, { type TabDef } from "@/components/Tabs";
import TrendsPanel from "@/components/TrendsPanel";
import Container from "@/components/ui/Container";
import { getReport } from "@/lib/api";
import { fmtDelta, flagClasses, flagLabel, isAbnormal } from "@/lib/format";
import type { Flag, LabResult, ReportResult } from "@/lib/types";

// Severity ordering so the most urgent values surface first.
const FLAG_RANK: Record<Flag, number> = {
  critical_low: 0,
  critical_high: 0,
  low: 1,
  high: 1,
  unknown: 2,
  normal: 3,
};

export default function ResultsPage({ params }: { params: { id: string } }) {
  const [report, setReport] = useState<ReportResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tab, setTab] = useState("overview");

  useEffect(() => {
    getReport(params.id)
      .then(setReport)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load report"));
  }, [params.id]);

  if (error) return <ErrorState message={error} />;
  if (!report) return <LoadingSkeleton />;
  if (report.status === "failed") return <ErrorState message={report.error ?? "Processing failed."} />;

  const sorted = [...report.results].sort(
    (a, b) => FLAG_RANK[a.flag] - FLAG_RANK[b.flag] || a.display_name.localeCompare(b.display_name),
  );
  const abnormal = sorted.filter((r) => isAbnormal(r.flag));

  const tabs: TabDef[] = [
    { id: "overview", label: "Overview", icon: "🧭" },
    { id: "labs", label: "Labs", icon: "🧪", badge: report.results.length },
    {
      id: "reasoning",
      label: "Reasoning",
      icon: "🧠",
      badge: report.n_abnormal || null,
      badgeTone: report.n_critical ? "critical" : "warn",
    },
    ...(report.patient_id ? [{ id: "trends", label: "Trends", icon: "📈" } as TabDef] : []),
    { id: "imaging", label: "Imaging", icon: "🩻" },
    { id: "ask", label: "Ask AI", icon: "💬" },
  ];

  return (
    <Container className="space-y-5 py-8">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Report analysis</h1>
          <p className="text-sm text-slate-500">{report.filename ?? "report"}</p>
        </div>
        <a
          href="/app"
          className="rounded-md border border-slate-300 px-3 py-1.5 text-sm font-medium text-slate-600 transition hover:bg-white dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
        >
          ← New analysis
        </a>
      </div>

      <PatientCard report={report} />

      {report.n_critical > 0 && (
        <div className="flex items-start gap-2 rounded-lg border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-800 dark:border-red-800 dark:bg-red-950/50 dark:text-red-200">
          <span className="text-lg leading-none">🚨</span>
          <span>
            <strong>{report.n_critical}</strong> value(s) are in a <strong>critical</strong> range.
            This tool does not diagnose — seek clinician review promptly.
          </span>
        </div>
      )}

      <Tabs tabs={tabs} active={tab} onChange={setTab} />

      <div className="min-h-[12rem]">
        {/* Overview */}
        <Section show={tab === "overview"}>
          <div className="grid grid-cols-3 gap-3">
            <SummaryTile label="Values found" value={report.results.length} tone="neutral" />
            <SummaryTile label="Abnormal" value={abnormal.length} tone="warn" />
            <SummaryTile label="Critical" value={report.n_critical} tone="critical" />
          </div>

          {abnormal.length > 0 ? (
            <div className="mt-4 rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
              <div className="mb-2 flex items-center justify-between">
                <h3 className="text-sm font-semibold">Flagged values</h3>
                <button
                  onClick={() => setTab("labs")}
                  className="text-xs font-medium text-slate-500 underline hover:text-slate-800 dark:hover:text-slate-200"
                >
                  view all {report.results.length}
                </button>
              </div>
              <ul className="divide-y divide-slate-100 dark:divide-slate-800">
                {abnormal.slice(0, 8).map((r) => (
                  <AbnormalRow key={r.analyte} r={r} />
                ))}
              </ul>
            </div>
          ) : (
            <p className="mt-4 rounded-lg border border-green-200 bg-green-50 px-4 py-3 text-sm text-green-800 dark:border-green-900/50 dark:bg-green-950/40 dark:text-green-200">
              ✓ All {report.results.length} extracted value(s) are within their reference ranges.
            </p>
          )}

          <div className="mt-3 flex flex-wrap gap-2">
            <NextButton onClick={() => setTab("reasoning")} label="🧠 See possible conditions" />
            <NextButton onClick={() => setTab("ask")} label="💬 Ask the assistant" />
            <NextButton onClick={() => setTab("imaging")} label="🩻 Add an image" />
          </div>

          {report.parse_meta && (
            <p className="mt-3 text-xs text-slate-400">
              Parsed with <span className="font-medium">{report.parse_meta.parser_backend}</span> ·{" "}
              {report.parse_meta.n_chars} chars · {report.parse_meta.n_tables} table(s)
            </p>
          )}
        </Section>

        {/* Labs */}
        <Section show={tab === "labs"}>
          {sorted.length === 0 ? (
            <EmptyState text="No recognized lab values were found. Try a lab report with named analytes and numeric results." />
          ) : (
            <div className="grid gap-4 sm:grid-cols-2">
              {sorted.map((r) => (
                <LabValueCard key={r.analyte} result={r} />
              ))}
            </div>
          )}
        </Section>

        {/* Reasoning */}
        <Section show={tab === "reasoning"}>
          {report.results.length > 0 ? (
            <ReasoningPanel reportId={report.report_id} />
          ) : (
            <EmptyState text="No lab values to reason about." />
          )}
        </Section>

        {/* Trends */}
        {report.patient_id && (
          <Section show={tab === "trends"}>
            <TrendsPanel patientId={report.patient_id} />
            <p className="mt-3 text-xs text-slate-400">
              Trends need at least two reports uploaded with the same patient ID
              (<code className="rounded bg-slate-100 px-1 dark:bg-slate-800">{report.patient_id}</code>).
            </p>
          </Section>
        )}

        {/* Imaging */}
        <Section show={tab === "imaging"}>
          <ImagePanel reportId={report.report_id} />
        </Section>

        {/* Ask AI */}
        <Section show={tab === "ask"}>
          <div className="space-y-5">
            <AssistantPanel reportId={report.report_id} patientId={report.patient_id} />
            <RagQnA reportId={report.report_id} />
          </div>
        </Section>
      </div>

      <p className="border-t border-slate-200 pt-4 text-xs text-slate-500 dark:border-slate-800">
        {report.disclaimer}
      </p>
    </Container>
  );
}

// Keep panels mounted (preserves chat/answer state; only cheap auto-fetches happen) and toggle
// visibility so switching tabs is instant.
function Section({ show, children }: { show: boolean; children: React.ReactNode }) {
  return <div className={show ? "" : "hidden"}>{children}</div>;
}

function PatientCard({ report }: { report: ReportResult }) {
  const p = report.patient;
  const items: [string, string][] = [
    ["Age", p.age !== null ? `${p.age}` : "unknown"],
    ["Sex", p.sex],
    ["Collected", report.collected_date ?? "—"],
    ["Patient ID", report.patient_id ?? "—"],
  ];
  return (
    <div className="flex flex-wrap gap-x-8 gap-y-2 rounded-xl border border-slate-200 bg-white px-4 py-3 dark:border-slate-800 dark:bg-slate-900">
      {items.map(([k, v]) => (
        <div key={k}>
          <div className="text-[11px] uppercase tracking-wide text-slate-400">{k}</div>
          <div className="text-sm font-medium">{v}</div>
        </div>
      ))}
      {p.source !== "unspecified" && (
        <div>
          <div className="text-[11px] uppercase tracking-wide text-slate-400">Source</div>
          <div className="text-sm font-medium">{p.source}</div>
        </div>
      )}
    </div>
  );
}

function AbnormalRow({ r }: { r: LabResult }) {
  const c = flagClasses(r.flag);
  const delta = fmtDelta(r.delta);
  return (
    <li className="flex items-center justify-between py-2 text-sm">
      <span className="flex items-center gap-2">
        <span className={`h-2 w-2 rounded-full ${c.dot}`} />
        {r.display_name}
      </span>
      <span className="flex items-center gap-3">
        <span className="tabular-nums text-slate-500">
          {r.value} {r.unit}
        </span>
        <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${c.bg} ${c.text}`}>
          {flagLabel(r.flag)}
          {delta && ` ${delta}`}
        </span>
      </span>
    </li>
  );
}

function NextButton({ onClick, label }: { onClick: () => void; label: string }) {
  return (
    <button
      onClick={onClick}
      className="rounded-full border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:bg-white dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
    >
      {label}
    </button>
  );
}

function SummaryTile({
  label,
  value,
  tone,
}: {
  label: string;
  value: number;
  tone: "neutral" | "warn" | "critical";
}) {
  const toneClass =
    tone === "critical"
      ? "text-red-600 dark:text-red-400"
      : tone === "warn"
        ? "text-amber-600 dark:text-amber-400"
        : "text-slate-900 dark:text-slate-100";
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 text-center dark:border-slate-800 dark:bg-slate-900">
      <div className={`text-3xl font-bold tabular-nums ${toneClass}`}>{value}</div>
      <div className="mt-1 text-xs text-slate-500">{label}</div>
    </div>
  );
}

function EmptyState({ text }: { text: string }) {
  return (
    <p className="rounded-lg border border-slate-200 bg-white p-6 text-sm text-slate-500 dark:border-slate-800 dark:bg-slate-900">
      {text}
    </p>
  );
}

function LoadingSkeleton() {
  return (
    <Container className="space-y-5 py-8">
      <div className="h-8 w-48 animate-pulse rounded bg-slate-200 dark:bg-slate-800" />
      <div className="h-16 animate-pulse rounded-xl bg-slate-200 dark:bg-slate-800" />
      <div className="h-10 w-full animate-pulse rounded-full bg-slate-200 dark:bg-slate-800" />
      <div className="grid grid-cols-3 gap-3">
        {[0, 1, 2].map((i) => (
          <div key={i} className="h-20 animate-pulse rounded-xl bg-slate-200 dark:bg-slate-800" />
        ))}
      </div>
      <p className="text-sm text-slate-400">Loading results…</p>
    </Container>
  );
}

function ErrorState({ message }: { message: string }) {
  return (
    <Container className="space-y-4 py-8">
      <div className="rounded-lg border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-800 dark:border-red-800 dark:bg-red-950/50 dark:text-red-200">
        {message}
      </div>
      <a href="/app" className="text-sm font-medium underline">
        ← Back to upload
      </a>
    </Container>
  );
}
