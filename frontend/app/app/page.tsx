import type { Metadata } from "next";
import UploadForm from "@/components/UploadForm";
import Container from "@/components/ui/Container";
import { FEATURES } from "@/lib/content";

export const metadata: Metadata = {
  title: "Analyze a report",
  description:
    "Upload a lab report and get flagged values, cited reasoning, trends, and grounded answers.",
};

export default function AppPage() {
  return (
    <Container>
      <div className="grid items-start gap-10 py-12 lg:grid-cols-5 lg:gap-12 lg:py-16">
        {/* Upload */}
        <div className="lg:col-span-3">
          <h1 className="text-3xl font-bold tracking-tight sm:text-4xl">Analyze a patient report</h1>
          <p className="mt-3 max-w-xl text-slate-600 dark:text-slate-300">
            Drop in a report and MediAI extracts the lab values, flags abnormalities against
            age/sex-adjusted ranges, and opens up reasoning, trends, imaging, and grounded Q&amp;A.
          </p>
          <div className="mt-6">
            <UploadForm />
          </div>
          <p className="mt-4 text-xs text-slate-400">
            No account needed. Everything runs locally against the MediAI API. Use synthetic or
            de-identified data only.
          </p>
        </div>

        {/* What you'll get */}
        <aside className="lg:col-span-2">
          <div className="rounded-2xl border border-slate-200 bg-slate-50 p-6 dark:border-slate-800 dark:bg-slate-900/50">
            <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-400">
              What you’ll get
            </h2>
            <ul className="mt-4 space-y-4">
              {FEATURES.map((f) => (
                <li key={f.id} className="flex items-start gap-3">
                  <span className="text-xl" aria-hidden>
                    {f.icon}
                  </span>
                  <div>
                    <p className="text-sm font-semibold">{f.title}</p>
                    <p className="text-sm text-slate-500 dark:text-slate-400">{f.tagline}</p>
                  </div>
                </li>
              ))}
            </ul>
          </div>
        </aside>
      </div>
    </Container>
  );
}
