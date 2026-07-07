import { computeBar } from "@/lib/bar";
import { fmtNum, flagClasses } from "@/lib/format";
import type { Flag, ReferenceRange } from "@/lib/types";

// Visualizes a single value against its normal band. The green zone is the reference range;
// the marker is the patient's value, colored by severity. Handles one-sided ranges gracefully.
export default function ReferenceRangeBar({
  value,
  flag,
  range,
}: {
  value: number;
  flag: Flag;
  range: ReferenceRange;
}) {
  const g = computeBar(value, range);
  const { dot } = flagClasses(flag);

  return (
    <div className="mt-3 select-none">
      <div className="relative h-3 w-full rounded-full bg-slate-200 dark:bg-slate-700">
        {/* Normal band */}
        <div
          className="absolute top-0 h-3 rounded-full bg-green-300/70 dark:bg-green-600/50"
          style={{ left: `${g.normalLeftPct}%`, width: `${g.normalWidthPct}%` }}
          aria-hidden
        />
        {/* Value marker */}
        <div
          className="absolute -top-1 flex -translate-x-1/2 flex-col items-center"
          style={{ left: `${g.valuePct}%` }}
        >
          <div className={`h-5 w-1.5 rounded-full ${dot} ring-2 ring-white dark:ring-slate-900`} />
        </div>
      </div>

      {/* Tick labels for the band edges */}
      <div className="relative mt-1 h-4 text-[10px] text-slate-500 dark:text-slate-400">
        {g.lowLabel !== null && (
          <span className="absolute -translate-x-1/2" style={{ left: `${g.normalLeftPct}%` }}>
            {fmtNum(g.lowLabel)}
          </span>
        )}
        {g.highLabel !== null && (
          <span
            className="absolute -translate-x-1/2"
            style={{ left: `${g.normalLeftPct + g.normalWidthPct}%` }}
          >
            {fmtNum(g.highLabel)}
          </span>
        )}
      </div>
      {g.valueClamped && (
        <p className="mt-0.5 text-[10px] italic text-slate-400">
          value is far outside the range (marker pinned to edge)
        </p>
      )}
    </div>
  );
}
