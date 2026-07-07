// Builds a self-contained, print-ready HTML report (inline CSS + inline SVG charts) from a
// ReportResult (+ optional reasoning). Every analyte gets a chart showing its value against the
// normal band, with the low/high bounds and critical thresholds labelled. Opened in a new tab it
// prints cleanly to PDF; it can also be downloaded as a standalone .html file.

import type { Flag, LabResult, ReasoningResult, ReportResult } from "./types";

function esc(s: string): string {
  return s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]!);
}

function fmt(n: number | null | undefined): string {
  if (n === null || n === undefined || Number.isNaN(n)) return "—";
  return Number(n.toFixed(2)).toString();
}

function flagLabel(f: Flag): string {
  return {
    normal: "Normal",
    low: "Low",
    high: "High",
    critical_low: "Critical low",
    critical_high: "Critical high",
    unknown: "No reference",
  }[f];
}

function flagColor(f: Flag): string {
  if (f === "normal") return "#16a34a";
  if (f === "critical_low" || f === "critical_high") return "#dc2626";
  if (f === "unknown") return "#64748b";
  return "#d97706"; // low / high
}

// Horizontal chart: grey track, green normal band, red critical ticks, coloured value marker.
function barSvg(r: LabResult): string {
  const rr = r.reference_range;
  if (!rr) return `<span class="muted">no reference range</span>`;
  const W = 320,
    H = 34,
    barY = 7,
    barH = 12,
    padX = 8;
  const { low: lo, high: hi, critical_low: cl, critical_high: ch } = rr;
  const v = r.value;
  const pts = [v, lo, hi, cl, ch].filter((x): x is number => x !== null && x !== undefined);
  let dmin = Math.min(...pts);
  let dmax = Math.max(...pts);
  let span = dmax - dmin;
  if (span <= 0) span = Math.abs(dmax) || 1;
  dmin -= span * 0.18;
  dmax += span * 0.18;
  const sx = (x: number) => padX + ((x - dmin) / (dmax - dmin)) * (W - 2 * padX);
  const bandLo = lo !== null ? sx(lo) : padX;
  const bandHi = hi !== null ? sx(hi) : W - padX;
  const vx = Math.max(padX, Math.min(W - padX, sx(v)));

  const tick = (x: number, label: string, col: string) =>
    `<line x1="${x.toFixed(1)}" y1="${barY - 3}" x2="${x.toFixed(1)}" y2="${barY + barH + 3}" stroke="${col}" stroke-width="1"/>` +
    `<text x="${x.toFixed(1)}" y="${H - 1}" font-size="8" text-anchor="middle" fill="${col}">${label}</text>`;

  let ticks = "";
  if (cl !== null) ticks += tick(sx(cl), fmt(cl), "#dc2626");
  if (ch !== null) ticks += tick(sx(ch), fmt(ch), "#dc2626");
  if (lo !== null) ticks += tick(sx(lo), fmt(lo), "#0f766e");
  if (hi !== null) ticks += tick(sx(hi), fmt(hi), "#0f766e");

  return `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" class="bar" role="img" aria-label="chart">
  <rect x="${padX}" y="${barY}" width="${W - 2 * padX}" height="${barH}" rx="6" fill="#e2e8f0"/>
  <rect x="${bandLo.toFixed(1)}" y="${barY}" width="${Math.max(0, bandHi - bandLo).toFixed(1)}" height="${barH}" rx="6" fill="#bbf7d0"/>
  ${ticks}
  <circle cx="${vx.toFixed(1)}" cy="${barY + barH / 2}" r="5.5" fill="${flagColor(r.flag)}" stroke="#fff" stroke-width="1.5"/>
</svg>`;
}

function labRow(r: LabResult): string {
  const rr = r.reference_range;
  const ref = rr ? `${fmt(rr.low)} – ${fmt(rr.high)} ${esc(rr.unit)}` : "—";
  const critParts: string[] = [];
  if (rr?.critical_low !== null && rr?.critical_low !== undefined) critParts.push(`&lt; ${fmt(rr.critical_low)}`);
  if (rr?.critical_high !== null && rr?.critical_high !== undefined) critParts.push(`&gt; ${fmt(rr.critical_high)}`);
  const crit = critParts.length ? critParts.join(" / ") : "—";
  const delta = r.delta && r.delta !== 0 ? ` (${r.delta > 0 ? "+" : ""}${fmt(r.delta)})` : "";
  return `<tr>
  <td><strong>${esc(r.display_name)}</strong>${r.loinc ? `<div class="muted">LOINC ${esc(r.loinc)}</div>` : ""}</td>
  <td class="num"><strong>${fmt(r.value)}</strong> ${esc(r.unit)}<span class="delta" style="color:${flagColor(r.flag)}">${delta}</span></td>
  <td class="num">${ref}</td>
  <td class="num crit">${crit}</td>
  <td><span class="badge" style="background:${flagColor(r.flag)}1a;color:${flagColor(r.flag)}">${flagLabel(r.flag)}</span></td>
  <td>${barSvg(r)}</td>
</tr>`;
}

function reasoningSection(reasoning: ReasoningResult | null): string {
  if (!reasoning || reasoning.abstained || reasoning.differentials.length === 0) return "";
  const rows = reasoning.differentials
    .map((d) => {
      const ev = d.evidence.map((e) => esc(e.display_name)).join(", ");
      return `<tr>
    <td><strong>${esc(d.condition)}</strong>${d.icd10 ? `<div class="muted">ICD-10 ${esc(d.icd10)}</div>` : ""}${d.urgent ? ` <span class="urgent">URGENT</span>` : ""}</td>
    <td>${esc(d.likelihood)} · ${Math.round(d.confidence * 100)}%</td>
    <td class="muted">${ev}</td>
  </tr>`;
    })
    .join("");
  return `<h2>Possible considerations <span class="muted">(AI-generated, non-diagnostic)</span></h2>
<p class="summary">${esc(reasoning.patient_summary)}</p>
<table class="reason">
  <thead><tr><th>Condition</th><th>Likelihood</th><th>Based on</th></tr></thead>
  <tbody>${rows}</tbody>
</table>`;
}

export function buildReportHtml(report: ReportResult, reasoning: ReasoningResult | null): string {
  const now = new Date().toLocaleString();
  const p = report.patient;
  const abnormal = report.results.filter(
    (r) => r.flag === "low" || r.flag === "high" || r.flag === "critical_low" || r.flag === "critical_high",
  ).length;
  const rows = report.results.map(labRow).join("");

  return `<!doctype html>
<html lang="en"><head><meta charset="utf-8"/>
<title>MediAI Report — ${esc(report.filename ?? report.report_id)}</title>
<style>
  * { box-sizing: border-box; }
  body { font-family: ui-sans-serif, system-ui, "Segoe UI", Roboto, Arial, sans-serif; color: #0f172a; margin: 0; padding: 28px; }
  h1 { font-size: 22px; margin: 0; }
  h2 { font-size: 15px; margin: 26px 0 8px; border-bottom: 2px solid #14b8a6; padding-bottom: 4px; }
  .brand { display: flex; align-items: center; gap: 8px; }
  .logo { width: 30px; height: 30px; border-radius: 7px; background: #0d9488; color: #fff; display: grid; place-items: center; font-size: 16px; }
  .sub { color: #64748b; font-size: 12px; }
  .muted { color: #94a3b8; font-size: 11px; }
  .meta { display: flex; flex-wrap: wrap; gap: 22px; margin: 16px 0; padding: 12px 16px; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; }
  .meta div .k { font-size: 10px; text-transform: uppercase; letter-spacing: .04em; color: #94a3b8; }
  .meta div .v { font-size: 14px; font-weight: 600; }
  .tiles { display: flex; gap: 12px; margin: 14px 0; }
  .tile { flex: 1; text-align: center; border: 1px solid #e2e8f0; border-radius: 10px; padding: 10px; }
  .tile .n { font-size: 24px; font-weight: 700; }
  .tile .l { font-size: 11px; color: #64748b; }
  table { width: 100%; border-collapse: collapse; font-size: 12px; }
  th { text-align: left; color: #475569; font-size: 10px; text-transform: uppercase; letter-spacing: .03em; border-bottom: 1px solid #cbd5e1; padding: 6px 8px; }
  td { padding: 8px; border-bottom: 1px solid #eef2f6; vertical-align: middle; }
  td.num { white-space: nowrap; }
  td.crit { color: #b91c1c; }
  .delta { font-size: 11px; }
  .badge { display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 600; }
  .urgent { background: #fee2e2; color: #b91c1c; font-size: 9px; font-weight: 700; padding: 1px 5px; border-radius: 4px; }
  .summary { font-size: 12px; color: #334155; white-space: pre-wrap; }
  .legend { font-size: 11px; color: #64748b; margin: 8px 0 0; }
  .legend b { color: #0f766e; } .legend .c { color: #dc2626; }
  .disclaimer { margin-top: 22px; padding-top: 10px; border-top: 1px solid #e2e8f0; font-size: 10px; color: #64748b; }
  @media print { body { padding: 0; } tr { page-break-inside: avoid; } h2 { page-break-after: avoid; }
    * { -webkit-print-color-adjust: exact; print-color-adjust: exact; } }
</style></head>
<body>
  <div class="brand"><span class="logo">🩺</span><div><h1>MediAI — Lab Analysis Report</h1>
    <div class="sub">Clinical decision support · generated ${esc(now)}</div></div></div>

  <div class="meta">
    <div><div class="k">Source file</div><div class="v">${esc(report.filename ?? "—")}</div></div>
    <div><div class="k">Age</div><div class="v">${p.age !== null ? p.age : "unknown"}</div></div>
    <div><div class="k">Sex</div><div class="v">${esc(p.sex)}</div></div>
    <div><div class="k">Collected</div><div class="v">${esc(report.collected_date ?? "—")}</div></div>
    <div><div class="k">Patient ID</div><div class="v">${esc(report.patient_id ?? "—")}</div></div>
  </div>

  <div class="tiles">
    <div class="tile"><div class="n">${report.results.length}</div><div class="l">Values found</div></div>
    <div class="tile"><div class="n" style="color:#d97706">${abnormal}</div><div class="l">Abnormal</div></div>
    <div class="tile"><div class="n" style="color:#dc2626">${report.n_critical}</div><div class="l">Critical</div></div>
  </div>

  <h2>Lab values</h2>
  <table>
    <thead><tr><th>Test</th><th>Result</th><th>Reference</th><th>Critical</th><th>Status</th><th>Value vs range</th></tr></thead>
    <tbody>${rows}</tbody>
  </table>
  <p class="legend">Chart: <b>green band</b> = normal range (low–high) · <span class="c">red ticks</span> = critical thresholds · dot = your value.</p>

  ${reasoningSection(reasoning)}

  <p class="disclaimer">${esc(report.disclaimer)}</p>
</body></html>`;
}
