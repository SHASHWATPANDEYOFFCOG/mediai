"use client";

export interface TabDef {
  id: string;
  label: string;
  icon?: string;
  badge?: number | string | null;
  badgeTone?: "neutral" | "warn" | "critical";
}

const BADGE_TONE: Record<NonNullable<TabDef["badgeTone"]>, string> = {
  neutral: "bg-slate-200 text-slate-700 dark:bg-slate-700 dark:text-slate-200",
  warn: "bg-amber-200 text-amber-900 dark:bg-amber-800/70 dark:text-amber-100",
  critical: "bg-red-200 text-red-900 dark:bg-red-800/70 dark:text-red-100",
};

// Sticky, scrollable pill tab bar. Controlled: the parent owns the active id.
export default function Tabs({
  tabs,
  active,
  onChange,
}: {
  tabs: TabDef[];
  active: string;
  onChange: (id: string) => void;
}) {
  return (
    <div className="sticky top-16 z-20 overflow-x-auto border-b border-slate-200 bg-white/90 py-2 backdrop-blur dark:border-slate-800 dark:bg-slate-950/90">
      <div className="flex gap-1">
        {tabs.map((t) => {
          const isActive = t.id === active;
          return (
            <button
              key={t.id}
              onClick={() => onChange(t.id)}
              aria-current={isActive ? "page" : undefined}
              className={`flex shrink-0 items-center gap-1.5 rounded-full px-3.5 py-1.5 text-sm font-medium transition ${
                isActive
                  ? "bg-slate-900 text-white shadow-sm dark:bg-slate-100 dark:text-slate-900"
                  : "text-slate-600 hover:bg-slate-200/70 dark:text-slate-300 dark:hover:bg-slate-800"
              }`}
            >
              {t.icon && <span aria-hidden>{t.icon}</span>}
              <span>{t.label}</span>
              {t.badge != null && t.badge !== 0 && (
                <span
                  className={`ml-0.5 rounded-full px-1.5 text-[10px] font-semibold tabular-nums ${
                    isActive
                      ? "bg-white/20 text-white dark:bg-slate-900/20 dark:text-slate-900"
                      : BADGE_TONE[t.badgeTone ?? "neutral"]
                  }`}
                >
                  {t.badge}
                </span>
              )}
            </button>
          );
        })}
      </div>
    </div>
  );
}
