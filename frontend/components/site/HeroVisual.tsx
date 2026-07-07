// Self-contained hero visual: a stylized "analyzed report" card (no external images → no layout
// shift, works offline). Decorative but described for assistive tech.

const ROWS = [
  { name: "Hemoglobin", value: "9.2 g/dL", pos: 8, flag: "Low", tone: "warn" },
  { name: "Potassium", value: "6.8 mmol/L", pos: 96, flag: "Critical", tone: "crit" },
  { name: "HbA1c", value: "7.8 %", pos: 88, flag: "High", tone: "warn" },
  { name: "Creatinine", value: "1.1 mg/dL", pos: 46, flag: "Normal", tone: "ok" },
];

const TONE: Record<string, { bar: string; badge: string; dot: string }> = {
  warn: { bar: "bg-amber-400", badge: "bg-amber-100 text-amber-800", dot: "bg-amber-500" },
  crit: { bar: "bg-red-500", badge: "bg-red-100 text-red-700", dot: "bg-red-500" },
  ok: { bar: "bg-emerald-400", badge: "bg-emerald-100 text-emerald-800", dot: "bg-emerald-500" },
};

export default function HeroVisual() {
  return (
    <div
      className="relative"
      role="img"
      aria-label="MediAI analysis preview: lab values flagged against reference ranges, with a critical potassium result and a cited differential."
    >
      {/* Glow */}
      <div
        className="absolute -inset-6 -z-10 rounded-full bg-gradient-to-tr from-brand-300/40 via-emerald-200/30 to-transparent blur-2xl dark:from-brand-800/40 dark:via-emerald-900/20"
        aria-hidden
      />

      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xl dark:border-slate-800 dark:bg-slate-900">
        <div className="mb-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className="grid h-8 w-8 place-items-center rounded-lg bg-brand-600 text-sm text-white">
              🩺
            </span>
            <div>
              <p className="text-sm font-semibold leading-tight">Lab report · analyzed</p>
              <p className="text-[11px] text-slate-400">15 values · 14 flagged · 1 critical</p>
            </div>
          </div>
          <span className="rounded-full bg-red-100 px-2 py-0.5 text-[10px] font-semibold text-red-700 dark:bg-red-900/50 dark:text-red-300">
            1 critical
          </span>
        </div>

        <div className="space-y-3">
          {ROWS.map((r) => {
            const t = TONE[r.tone];
            return (
              <div key={r.name}>
                <div className="flex items-center justify-between text-sm">
                  <span className="flex items-center gap-1.5 font-medium">
                    <span className={`h-2 w-2 rounded-full ${t.dot}`} />
                    {r.name}
                  </span>
                  <span className="flex items-center gap-2">
                    <span className="tabular-nums text-slate-500">{r.value}</span>
                    <span className={`rounded-full px-2 py-0.5 text-[10px] font-medium ${t.badge}`}>
                      {r.flag}
                    </span>
                  </span>
                </div>
                <div className="relative mt-1.5 h-2 w-full rounded-full bg-slate-100 dark:bg-slate-800">
                  <div className="absolute inset-y-0 left-[30%] right-[30%] rounded-full bg-emerald-200/70 dark:bg-emerald-800/50" />
                  <div
                    className={`absolute top-1/2 h-3.5 w-1.5 -translate-x-1/2 -translate-y-1/2 rounded-full ${t.bar} ring-2 ring-white dark:ring-slate-900`}
                    style={{ left: `${r.pos}%` }}
                  />
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Floating chips */}
      <div className="absolute -right-3 -top-3 rotate-3 rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs shadow-lg dark:border-slate-800 dark:bg-slate-900 sm:-right-6">
        <p className="font-semibold text-red-600">⚠ Hyperkalemia</p>
        <p className="text-[11px] text-slate-400">likely · urgent · cited</p>
      </div>
      <div className="absolute -bottom-4 -left-3 -rotate-2 rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs shadow-lg dark:border-slate-800 dark:bg-slate-900 sm:-left-6">
        <p className="font-semibold text-brand-700 dark:text-brand-300">📚 Grounded answer</p>
        <p className="text-[11px] text-slate-400">faithfulness 100% · 2 sources</p>
      </div>
    </div>
  );
}
