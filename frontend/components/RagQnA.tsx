"use client";

import { useState } from "react";
import { ragQuery } from "@/lib/api";
import type { RagAnswer } from "@/lib/types";

// Phase 3: grounded, cited Q&A. Answers come only from the knowledge base; when a reportId is
// given, the query is expanded with the patient's abnormal analytes (follow-up "explain my
// results"). Inline [n] markers link to the citation list; out-of-scope questions abstain.
export default function RagQnA({ reportId }: { reportId?: string }) {
  const [question, setQuestion] = useState("");
  const [data, setData] = useState<RagAnswer | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const suggestions = reportId
    ? [
        "What do my abnormal results mean?",
        "Why might my hemoglobin be low?",
        "Is a high potassium level dangerous?",
      ]
    : [
        "What does a low hemoglobin mean?",
        "What HbA1c level indicates diabetes?",
        "What is eGFR?",
      ];

  async function ask(q: string) {
    const query = q.trim();
    if (!query) return;
    setLoading(true);
    setError(null);
    try {
      setData(await ragQuery(query, reportId));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Ask failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="rounded-xl border border-emerald-200 bg-emerald-50/40 p-5 dark:border-emerald-900/60 dark:bg-emerald-950/20">
      <h2 className="flex items-center gap-2 text-lg font-semibold">
        <span>📚</span> Ask about these results
        <span className="rounded bg-emerald-200 px-1.5 py-0.5 text-[10px] font-medium text-emerald-800 dark:bg-emerald-800 dark:text-emerald-100">
          grounded · cited
        </span>
      </h2>
      <p className="mt-1 text-xs text-slate-500">
        Answers come only from a small medical knowledge base and always cite their sources. If a
        question isn&apos;t covered, MediAI says so rather than guessing.
      </p>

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
          placeholder="Ask a question about lab results…"
          className="flex-1 rounded-md border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
        />
        <button
          type="submit"
          disabled={loading}
          className="rounded-md bg-slate-900 px-4 py-2 text-sm font-medium text-white disabled:opacity-60 dark:bg-slate-100 dark:text-slate-900"
        >
          {loading ? "…" : "Ask"}
        </button>
      </form>

      <div className="mt-2 flex flex-wrap gap-1.5">
        {suggestions.map((s) => (
          <button
            key={s}
            onClick={() => {
              setQuestion(s);
              ask(s);
            }}
            className="rounded-full border border-slate-300 px-2.5 py-1 text-[11px] text-slate-600 hover:bg-white dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
          >
            {s}
          </button>
        ))}
      </div>

      {error && <p className="mt-3 text-sm text-red-600 dark:text-red-400">{error}</p>}

      {data && (
        <div className="mt-4 rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
          {data.insufficient_evidence ? (
            <p className="text-sm text-slate-600 dark:text-slate-300">{data.answer}</p>
          ) : (
            <>
              <p className="text-sm leading-relaxed text-slate-800 dark:text-slate-100">
                {renderWithCitations(data.answer)}
              </p>

              <div className="mt-3 space-y-2">
                {data.citations.map((c, i) => (
                  <div
                    key={c.chunk_id}
                    className="rounded-md border border-slate-200 bg-slate-50 p-2 text-xs dark:border-slate-800 dark:bg-slate-800/50"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-medium">
                        [{i + 1}] {c.title}
                      </span>
                      <span className="text-[10px] text-slate-400">
                        {c.source_type} · {c.date}
                      </span>
                    </div>
                    <p className="mt-1 text-slate-500 dark:text-slate-400">{c.snippet}</p>
                    <div className="mt-1 flex items-center gap-2 text-[10px] text-slate-400">
                      <span>{c.source}</span>
                      {c.url && (
                        <a
                          href={c.url}
                          target="_blank"
                          rel="noreferrer"
                          className="underline hover:text-slate-600"
                        >
                          source ↗
                        </a>
                      )}
                    </div>
                  </div>
                ))}
              </div>

              <p className="mt-3 text-[11px] text-slate-400">
                faithfulness {Math.round(data.faithfulness * 100)}% · {data.embedder} embedder ·{" "}
                {data.generator} · {data.retriever}
                {data.query_terms.length > 0 && (
                  <> · grounded on: {data.query_terms.slice(0, 6).join(", ")}</>
                )}
              </p>
            </>
          )}
          <p className="mt-3 border-t border-slate-200 pt-2 text-[11px] text-slate-500 dark:border-slate-800">
            {data.disclaimer}
          </p>
        </div>
      )}
    </section>
  );
}

// Turn "[1]" markers in the answer into small superscript badges.
function renderWithCitations(answer: string): React.ReactNode[] {
  const parts = answer.split(/(\[\d+\])/g);
  return parts.map((part, i) => {
    const m = part.match(/^\[(\d+)\]$/);
    if (m) {
      return (
        <sup
          key={i}
          className="mx-0.5 rounded bg-emerald-100 px-1 text-[9px] font-semibold text-emerald-700 dark:bg-emerald-900/50 dark:text-emerald-300"
        >
          {m[1]}
        </sup>
      );
    }
    return <span key={i}>{part}</span>;
  });
}
