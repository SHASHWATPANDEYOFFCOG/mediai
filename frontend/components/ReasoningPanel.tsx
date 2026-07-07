"use client";

import { useEffect, useState } from "react";
import { getReasoning } from "@/lib/api";
import { fmtConfidence, likelihoodClasses } from "@/lib/format";
import type { Differential, ReasoningResult } from "@/lib/types";

// Phase 2: AI-generated differentials from the flagged labs. Every item shows its confidence,
// likelihood band, the specific lab evidence it rests on, and next steps. Loud, non-diagnostic
// framing throughout. Loads lazily so the labs dashboard renders first.
export default function ReasoningPanel({ reportId }: { reportId: string }) {
  const [data, setData] = useState<ReasoningResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [audience, setAudience] = useState<"patient" | "clinician">("patient");

  useEffect(() => {
    getReasoning(reportId)
      .then(setData)
      .catch((e) => setError(e instanceof Error ? e.message : "Reasoning unavailable"));
  }, [reportId]);

  return (
    <section className="rounded-xl border border-indigo-200 bg-indigo-50/40 p-5 dark:border-indigo-900/60 dark:bg-indigo-950/20">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="flex items-center gap-2 text-lg font-semibold">
          <span>🧠</span> Clinical reasoning
          <span className="rounded bg-indigo-200 px-1.5 py-0.5 text-[10px] font-medium text-indigo-800 dark:bg-indigo-800 dark:text-indigo-100">
            AI · non-diagnostic
          </span>
        </h2>
        {data && (
          <span className="text-[11px] text-slate-500">
            via {data.provider}
            {data.model ? ` (${data.model})` : ""}
          </span>
        )}
      </div>

      {!data && !error && (
        <p className="mt-3 text-sm text-slate-500">Generating differentials…</p>
      )}
      {error && (
        <p className="mt-3 text-sm text-red-600 dark:text-red-400">
          Reasoning could not be generated: {error}
        </p>
      )}

      {data && (
        <>
          {data.urgent_flags.length > 0 && (
            <div className="mt-3 rounded-md border border-red-300 bg-red-50 px-3 py-2 text-sm text-red-800 dark:border-red-800 dark:bg-red-950/50 dark:text-red-200">
              Urgent: {data.urgent_flags.join(", ")} — seek clinician review promptly.
            </div>
          )}

          {/* Audience toggle for the dual summaries */}
          <div className="mt-4">
            <div className="mb-2 inline-flex rounded-md border border-slate-300 p-0.5 text-xs dark:border-slate-700">
              {(["patient", "clinician"] as const).map((a) => (
                <button
                  key={a}
                  onClick={() => setAudience(a)}
                  className={`rounded px-3 py-1 capitalize ${
                    audience === a
                      ? "bg-slate-900 text-white dark:bg-slate-100 dark:text-slate-900"
                      : "text-slate-600 dark:text-slate-300"
                  }`}
                >
                  {a}
                </button>
              ))}
            </div>
            <pre className="whitespace-pre-wrap rounded-md bg-white p-3 text-sm text-slate-700 dark:bg-slate-900 dark:text-slate-200">
              {audience === "patient" ? data.patient_summary : data.clinician_summary}
            </pre>
          </div>

          {data.abstained ? (
            <p className="mt-4 rounded-md bg-slate-100 px-3 py-2 text-sm text-slate-600 dark:bg-slate-800 dark:text-slate-300">
              MediAI abstained from suggesting conditions{data.abstain_reason ? `: ${data.abstain_reason}` : "."}
            </p>
          ) : (
            <ul className="mt-4 space-y-3">
              {data.differentials.map((d) => (
                <DifferentialItem key={d.condition} d={d} />
              ))}
            </ul>
          )}

          <p className="mt-4 border-t border-indigo-200 pt-3 text-[11px] text-slate-500 dark:border-indigo-900/60">
            {data.disclaimer}
          </p>
        </>
      )}
    </section>
  );
}

function DifferentialItem({ d }: { d: Differential }) {
  const lc = likelihoodClasses(d.likelihood);
  return (
    <li className="rounded-lg border border-slate-200 bg-white p-3 dark:border-slate-800 dark:bg-slate-900">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="font-medium">{d.condition}</span>
          {d.icd10 && <span className="text-[10px] text-slate-400">ICD-10 {d.icd10}</span>}
          {d.urgent && (
            <span className="rounded bg-red-100 px-1.5 py-0.5 text-[10px] font-semibold text-red-700 dark:bg-red-900/50 dark:text-red-300">
              URGENT
            </span>
          )}
        </div>
        <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${lc.bg} ${lc.text}`}>
          {d.likelihood} · {fmtConfidence(d.confidence)}
        </span>
      </div>

      {/* Confidence meter */}
      <div className="mt-2 h-1.5 w-full rounded-full bg-slate-200 dark:bg-slate-700">
        <div
          className="h-1.5 rounded-full bg-indigo-400 dark:bg-indigo-500"
          style={{ width: `${Math.round(d.confidence * 100)}%` }}
        />
      </div>

      <p className="mt-2 text-xs text-slate-600 dark:text-slate-300">{d.rationale}</p>

      {d.evidence.length > 0 && (
        <div className="mt-2 flex flex-wrap gap-1">
          {d.evidence.map((e) => (
            <span
              key={e.analyte}
              className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] text-slate-600 dark:bg-slate-800 dark:text-slate-300"
              title={`${e.value} ${e.unit} (${e.flag})`}
            >
              {e.display_name}: {e.value} {e.unit}
            </span>
          ))}
        </div>
      )}

      {d.next_steps && (
        <p className="mt-2 text-[11px] text-slate-500">
          <span className="font-medium">Suggested work-up:</span> {d.next_steps}
        </p>
      )}
    </li>
  );
}
