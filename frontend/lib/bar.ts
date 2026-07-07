// Geometry for the reference-range bar: map a value + its normal band onto a 0–100% track.
// Handles two-sided bands (low & high), and one-sided bands (only high, e.g. cholesterol;
// only low, e.g. HDL). Pure function → unit-testable without a DOM.

import type { ReferenceRange } from "./types";

export interface BarGeometry {
  domainMin: number;
  domainMax: number;
  normalLeftPct: number;
  normalWidthPct: number;
  valuePct: number;
  valueClamped: boolean; // value fell outside the drawn domain and was pinned to an edge
  lowLabel: number | null;
  highLabel: number | null;
}

function clampPct(p: number): number {
  return Math.max(0, Math.min(100, p));
}

export function computeBar(value: number, range: ReferenceRange): BarGeometry {
  const low = range.low;
  const high = range.high;

  let domainMin: number;
  let domainMax: number;

  if (low !== null && high !== null) {
    const span = high - low || Math.abs(high) || 1;
    const pad = span * 0.6;
    domainMin = low - pad;
    domainMax = high + pad;
  } else if (high !== null) {
    // Upper-bound only: floor at 0, headroom above the limit and the value.
    domainMin = 0;
    domainMax = Math.max(high * 1.6, value * 1.15, high + 1);
  } else if (low !== null) {
    // Lower-bound only: floor at 0, headroom above the floor and the value.
    domainMin = 0;
    domainMax = Math.max(low * 2, value * 1.5, low + 1);
  } else {
    domainMin = 0;
    domainMax = Math.max(value * 1.5, 1);
  }

  // Make sure the value is visible even when extreme.
  if (value < domainMin) domainMin = value - (domainMax - value) * 0.1;
  if (value > domainMax) domainMax = value + (value - domainMin) * 0.1;

  const width = domainMax - domainMin || 1;
  const toPct = (x: number) => clampPct(((x - domainMin) / width) * 100);

  const normalStart = low !== null ? low : domainMin;
  const normalEnd = high !== null ? high : domainMax;
  const normalLeftPct = toPct(normalStart);
  const normalWidthPct = clampPct(toPct(normalEnd) - normalLeftPct);

  const rawValuePct = ((value - domainMin) / width) * 100;

  return {
    domainMin,
    domainMax,
    normalLeftPct,
    normalWidthPct,
    valuePct: clampPct(rawValuePct),
    valueClamped: rawValuePct < 0 || rawValuePct > 100,
    lowLabel: low,
    highLabel: high,
  };
}
