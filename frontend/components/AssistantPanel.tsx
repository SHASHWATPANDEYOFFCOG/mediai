"use client";

import { useState } from "react";
import { assistantAsk } from "@/lib/api";
import type { AssistantAnswer } from "@/lib/types";

// Phase 4: agentic assistant. Routes each question to a tool over Phases 1-3 (summary, reasoning,
// trends, knowledge RAG, reference ranges) and shows a transparent tool trace + citations.
export default function AssistantPanel({
  reportId,
  patientId,
}: {
  reportId?: string;
  patientId?: string | null;
}) {
  const [turns, setTurns] = useState<{ q: string; a: AssistantAnswer }[]>([]);
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const suggestions = [
    "What do my abnormal results mean?",
    "Why might these values be abnormal?",
    ...(patientId ? ["How are my results trending over time?"] : []),
    "What is a normal potassium range?",
  ];

  async function ask(q: string) {
    const query = q.trim();
    if (!query) return;
    setLoading(true);
    setError(null);
    try {
      const a = await assistantAsk(query, reportId, patientId ?? undefined);
      setTurns((t) => [...t, { q: query, a }]);
      setQuestion("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Assistant failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="rounded-xl border border-violet-200 bg-violet-50/40 p-5 dark:border-violet-900/60 dark:bg-violet-950/20">
      <h2 className="flex items-center gap-2 text-lg font-semibold">
        <span>💬</span> Clinical assistant
        <span className="rounded bg-violet-200 px-1.5 py-0.5 text-[10px] font-medium text-violet-800 dark:bg-violet-800 dark:text-violet-100">
          agentic · tool-use
        </span>
      </h2>
      <p className="mt-1 text-xs text-slate-500">
        Ask about this report, its trends, or general concepts. The assistant picks the right tool
        and shows its work. Not medical advice.
      </p>

      <div className="mt-3 space-y-3">
        {turns.map((t, i) => (
          <div key={i} className="space-y-1">
            <p className="text-sm font-medium text-slate-700 dark:text-slate-200">🧑 {t.q}</p>
            <div className="rounded-lg border border-slate-200 bg-white p-3 dark:border-slate-800 dark:bg-slate-900">
              <div className="mb-1 flex flex-wrap items-center gap-1">
                <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] text-slate-500 dark:bg-slate-800">
                  intent: {t.a.intent}
                </span>
                {t.a.tool_trace.map((tc, j) => (
                  <span
                    key={j}
                    className="rounded bg-violet-100 px-1.5 py-0.5 text-[10px] text-violet-700 dark:bg-violet-900/50 dark:text-violet-300"
                    title={tc.result_summary}
                  >
                    🔧 {tc.tool}
                  </span>
                ))}
              </div>
              <p className="whitespace-pre-wrap text-sm text-slate-800 dark:text-slate-100">
                {t.a.answer}
              </p>
              {t.a.citations.length > 0 && (
                <ul className="mt-2 space-y-0.5">
                  {t.a.citations.map((c, k) => (
                    <li key={c.chunk_id} className="text-[11px] text-slate-500">
                      [{k + 1}] {c.title} — {c.source_type} · {c.date}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        ))}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          ask(question);
        }}
        className="mt-3 flex gap-2"
      >
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask the assistant…"
          className="flex-1 rounded-md border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
        />
        <button
          type="submit"
          disabled={loading}
          className="rounded-md bg-slate-900 px-4 py-2 text-sm font-medium text-white disabled:opacity-60 dark:bg-slate-100 dark:text-slate-900"
        >
          {loading ? "…" : "Send"}
        </button>
      </form>

      {turns.length === 0 && (
        <div className="mt-2 flex flex-wrap gap-1.5">
          {suggestions.map((s) => (
            <button
              key={s}
              onClick={() => ask(s)}
              className="rounded-full border border-slate-300 px-2.5 py-1 text-[11px] text-slate-600 hover:bg-white dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
            >
              {s}
            </button>
          ))}
        </div>
      )}

      {error && <p className="mt-2 text-sm text-red-600 dark:text-red-400">{error}</p>}
    </section>
  );
}
