"use client";

import { useState } from "react";
import { analyzeImage } from "@/lib/api";
import type { ImageAnalysis, Modality } from "@/lib/types";

// Phase 5: multimodal image analysis. On CPU this shows non-diagnostic quality metrics and an
// explicit abstention; MedSigLIP findings + Grad-CAM appear when the GPU backend is enabled. If a
// reportId is passed, the result is fused with the report's labs.
export default function ImagePanel({ reportId }: { reportId?: string }) {
  const [file, setFile] = useState<File | null>(null);
  const [modality, setModality] = useState<Modality>("chest_xray");
  const [data, setData] = useState<ImageAnalysis | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!file) return;
    setLoading(true);
    setError(null);
    try {
      setData(await analyzeImage(file, modality, reportId));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed");
    } finally {
      setLoading(false);
    }
  }

  const q = data?.quality;

  return (
    <section className="rounded-xl border border-fuchsia-200 bg-fuchsia-50/40 p-5 dark:border-fuchsia-900/60 dark:bg-fuchsia-950/20">
      <h2 className="flex items-center gap-2 text-lg font-semibold">
        <span>🩻</span> Medical image analysis
        <span className="rounded bg-fuchsia-200 px-1.5 py-0.5 text-[10px] font-medium text-fuchsia-800 dark:bg-fuchsia-800 dark:text-fuchsia-100">
          multimodal
        </span>
      </h2>
      <p className="mt-1 text-xs text-slate-500">
        Upload an X-ray/ECG (synthetic). On CPU, MediAI reports image quality and{" "}
        <strong>abstains from diagnosis</strong> — findings need the GPU vision model.
      </p>

      <form onSubmit={submit} className="mt-3 flex flex-wrap items-center gap-2">
        <input
          type="file"
          accept=".png,.jpg,.jpeg,.bmp,.gif"
          onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          className="text-sm file:mr-3 file:rounded-md file:border-0 file:bg-slate-900 file:px-3 file:py-1.5 file:text-xs file:text-white dark:file:bg-slate-100 dark:file:text-slate-900"
        />
        <select
          value={modality}
          onChange={(e) => setModality(e.target.value as Modality)}
          className="rounded-md border border-slate-300 bg-transparent px-2 py-1.5 text-sm dark:border-slate-700"
        >
          <option value="chest_xray">chest x-ray</option>
          <option value="ecg">ECG</option>
          <option value="ct">CT</option>
          <option value="mri">MRI</option>
          <option value="other">other</option>
        </select>
        <button
          type="submit"
          disabled={loading || !file}
          className="rounded-md bg-slate-900 px-4 py-1.5 text-sm font-medium text-white disabled:opacity-60 dark:bg-slate-100 dark:text-slate-900"
        >
          {loading ? "Analyzing…" : "Analyze"}
        </button>
      </form>

      {error && <p className="mt-2 text-sm text-red-600 dark:text-red-400">{error}</p>}

      {data && (
        <div className="mt-4 rounded-lg border border-slate-200 bg-white p-4 text-sm dark:border-slate-800 dark:bg-slate-900">
          <p className="text-slate-700 dark:text-slate-200">{data.summary}</p>

          {q && (
            <div className="mt-2 grid grid-cols-2 gap-x-4 gap-y-1 text-xs text-slate-500 sm:grid-cols-4">
              <Metric label="format" value={q.format ?? "—"} />
              <Metric label="size" value={q.width ? `${q.width}×${q.height}` : "—"} />
              <Metric label="brightness" value={q.mean_brightness ?? "—"} />
              <Metric label="contrast" value={q.contrast ?? "—"} />
            </div>
          )}

          {data.abstained ? (
            <p className="mt-3 rounded-md bg-slate-100 px-3 py-2 text-xs text-slate-600 dark:bg-slate-800 dark:text-slate-300">
              {data.abstain_reason}
            </p>
          ) : (
            <ul className="mt-3 space-y-1">
              {data.findings.map((f) => (
                <li key={f.label} className="flex items-center justify-between text-sm">
                  <span>
                    {f.label} {f.urgent && <span className="text-red-600">⚠</span>}
                  </span>
                  <span className="text-slate-500">{Math.round(f.confidence * 100)}%</span>
                </li>
              ))}
            </ul>
          )}

          {data.fusion && (
            <div className="mt-3 rounded-md border border-fuchsia-200 bg-fuchsia-50 p-2 text-xs dark:border-fuchsia-900/60 dark:bg-fuchsia-950/30">
              <p className="font-medium">Image + labs (fused)</p>
              <p className="mt-1 text-slate-600 dark:text-slate-300">{data.fusion.joint_summary}</p>
            </div>
          )}

          <p className="mt-3 border-t border-slate-200 pt-2 text-[11px] text-slate-500 dark:border-slate-800">
            {data.disclaimer}
          </p>
        </div>
      )}
    </section>
  );
}

function Metric({ label, value }: { label: string; value: string | number }) {
  return (
    <div>
      <span className="text-slate-400">{label}: </span>
      <span className="tabular-nums">{value}</span>
    </div>
  );
}
