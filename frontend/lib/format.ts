// Presentation helpers shared across components. Pure functions → trivially testable.

import type { Flag, Likelihood } from "./types";

export function flagLabel(flag: Flag): string {
  switch (flag) {
    case "normal":
      return "Normal";
    case "low":
      return "Low";
    case "high":
      return "High";
    case "critical_low":
      return "Critically Low";
    case "critical_high":
      return "Critically High";
    case "unknown":
      return "No reference";
  }
}

// Tailwind classes keyed by flag severity. `critical_*` is loudest, `unknown` is muted.
export function flagClasses(flag: Flag): { text: string; bg: string; dot: string } {
  switch (flag) {
    case "normal":
      return { text: "text-green-700 dark:text-green-400", bg: "bg-green-100 dark:bg-green-900/40", dot: "bg-green-500" };
    case "low":
    case "high":
      return { text: "text-amber-700 dark:text-amber-400", bg: "bg-amber-100 dark:bg-amber-900/40", dot: "bg-amber-500" };
    case "critical_low":
    case "critical_high":
      return { text: "text-red-700 dark:text-red-400", bg: "bg-red-100 dark:bg-red-900/40", dot: "bg-red-500" };
    case "unknown":
      return { text: "text-slate-600 dark:text-slate-400", bg: "bg-slate-100 dark:bg-slate-800", dot: "bg-slate-400" };
  }
}

export function isAbnormal(flag: Flag): boolean {
  return flag === "low" || flag === "high" || flag === "critical_low" || flag === "critical_high";
}

// Compact number: keep up to 2 decimals but drop trailing zeros.
export function fmtNum(n: number | null | undefined): string {
  if (n === null || n === undefined || Number.isNaN(n)) return "—";
  return Number(n.toFixed(2)).toString();
}

export function fmtDelta(delta: number | null): string {
  if (delta === null || delta === 0) return "";
  const sign = delta > 0 ? "+" : "";
  return `${sign}${fmtNum(delta)}`;
}

// Confidence as a rounded percentage for the UI.
export function fmtConfidence(c: number): string {
  return `${Math.round(c * 100)}%`;
}

// Likelihood badge styling (Phase 2 reasoning). Deliberately muted — never "certain".
export function likelihoodClasses(l: Likelihood): { text: string; bg: string } {
  switch (l) {
    case "probable":
      return { text: "text-indigo-700 dark:text-indigo-300", bg: "bg-indigo-100 dark:bg-indigo-900/40" };
    case "likely":
      return { text: "text-sky-700 dark:text-sky-300", bg: "bg-sky-100 dark:bg-sky-900/40" };
    case "possible":
      return { text: "text-slate-700 dark:text-slate-300", bg: "bg-slate-100 dark:bg-slate-800" };
    case "consider":
      return { text: "text-slate-500 dark:text-slate-400", bg: "bg-slate-50 dark:bg-slate-800/60" };
  }
}
