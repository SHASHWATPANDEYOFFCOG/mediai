import ReferenceRangeBar from "./ReferenceRangeBar";
import { fmtConfidence, fmtDelta, fmtNum, flagClasses, flagLabel } from "@/lib/format";
import type { LabResult } from "@/lib/types";

// One lab value: name, value+unit, severity badge, reference-range bar, delta, LOINC,
// extraction confidence, source snippet, and any notes (unit/age/sex assumptions).
export default function LabValueCard({ result }: { result: LabResult }) {
  const c = flagClasses(result.flag);
  const rr = result.reference_range;
  const delta = fmtDelta(result.delta);

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h3 className="font-semibold leading-tight">{result.display_name}</h3>
          {result.loinc && (
            <p className="text-[11px] text-slate-400">LOINC {result.loinc}</p>
          )}
        </div>
        <span
          className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium ${c.bg} ${c.text}`}
        >
          <span className={`h-1.5 w-1.5 rounded-full ${c.dot}`} />
          {flagLabel(result.flag)}
        </span>
      </div>

      <div className="mt-2 flex items-baseline gap-2">
        <span className="text-2xl font-bold tabular-nums">{fmtNum(result.value)}</span>
        <span className="text-sm text-slate-500">{result.unit}</span>
        {delta && (
          <span className={`text-xs font-medium ${c.text}`}>({delta} vs range)</span>
        )}
      </div>

      {result.original_unit && result.original_unit !== result.unit && (
        <p className="text-[11px] text-slate-400">
          reported {fmtNum(result.original_value)} {result.original_unit} → normalized
        </p>
      )}

      {rr ? (
        <>
          <ReferenceRangeBar value={result.value} flag={result.flag} range={rr} />
          <div className="mt-2 flex flex-wrap items-center justify-between gap-x-4 gap-y-1 text-[11px] text-slate-500 dark:text-slate-400">
            <span>
              Reference: {rr.low !== null ? fmtNum(rr.low) : "—"}
              {" – "}
              {rr.high !== null ? fmtNum(rr.high) : "—"} {rr.unit}
              {rr.sex !== "unknown" ? ` · ${rr.sex}` : ""}
            </span>
            <span>confidence {fmtConfidence(result.confidence)}</span>
          </div>
          {rr.source && (
            <p className="mt-0.5 text-[10px] italic text-slate-400">range source: {rr.source}</p>
          )}
        </>
      ) : (
        <p className="mt-3 rounded-md bg-slate-100 px-2 py-1 text-xs text-slate-500 dark:bg-slate-800">
          No reference range for this patient context — value shown without a flag.
        </p>
      )}

      {result.notes.length > 0 && (
        <ul className="mt-2 space-y-0.5">
          {result.notes.map((n, i) => (
            <li key={i} className="text-[11px] text-slate-400">
              • {n}
            </li>
          ))}
        </ul>
      )}

      {result.source_text && (
        <details className="mt-2">
          <summary className="cursor-pointer text-[11px] text-slate-400 hover:text-slate-600">
            source text
          </summary>
          <pre className="mt-1 overflow-x-auto rounded bg-slate-50 p-2 text-[10px] text-slate-500 dark:bg-slate-800/60">
            {result.source_text}
          </pre>
        </details>
      )}
    </div>
  );
}
