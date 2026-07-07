import type { Metadata } from "next";
import Link from "next/link";
import Badge from "@/components/ui/Badge";
import Button from "@/components/ui/Button";
import Container from "@/components/ui/Container";
import { Section, SectionHeading } from "@/components/ui/Section";
import { TIERS } from "@/lib/content";

export const metadata: Metadata = {
  title: "Pricing",
  description: "Start free on CPU, add the GPU model stack, or run the multi-tenant platform.",
};

// Comparison matrix: which tiers include each capability.
const MATRIX: { label: string; tiers: [boolean, boolean, boolean] }[] = [
  { label: "Parse · extract · flag", tiers: [true, true, true] },
  { label: "Reasoning + grounded Q&A (CPU)", tiers: [true, true, true] },
  { label: "Trends & agentic assistant", tiers: [true, true, true] },
  { label: "FHIR / HL7 export", tiers: [true, true, true] },
  { label: "MedGemma reasoning (GPU)", tiers: [false, true, true] },
  { label: "MedCPT retrieval + rerank (GPU)", tiers: [false, true, true] },
  { label: "MedSigLIP + Grad-CAM imaging (GPU)", tiers: [false, true, true] },
  { label: "Multi-tenant + SSO/RBAC", tiers: [false, false, true] },
  { label: "Audit log + right-to-erasure", tiers: [false, false, true] },
  { label: "Kubernetes + GPU autoscaling", tiers: [false, false, true] },
];

export default function PricingPage() {
  return (
    <>
      <Container>
        <div className="mx-auto max-w-3xl py-16 text-center sm:py-20">
          <p className="text-sm font-semibold uppercase tracking-wide text-brand-600 dark:text-brand-400">
            Pricing
          </p>
          <h1 className="mt-2 text-4xl font-bold tracking-tight sm:text-5xl">
            Start on CPU. Scale to GPU when you’re ready.
          </h1>
          <p className="mt-5 text-lg text-slate-600 dark:text-slate-300">
            The same interfaces run everywhere — a config flag lights up the heavier medical models.
            (Demo pricing for a research prototype.)
          </p>
        </div>
      </Container>

      <Container>
        <div className="grid gap-6 lg:grid-cols-3">
          {TIERS.map((t) => (
            <div
              key={t.name}
              className={`relative flex flex-col rounded-2xl border p-6 ${
                t.featured
                  ? "border-brand-400 bg-white shadow-xl ring-1 ring-brand-400 dark:border-brand-500 dark:bg-slate-900"
                  : "border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900"
              }`}
            >
              {t.featured && (
                <div className="absolute -top-3 left-6">
                  <Badge tone="brand">Most complete</Badge>
                </div>
              )}
              <h2 className="text-lg font-semibold">{t.name}</h2>
              <div className="mt-3 flex items-baseline gap-1">
                <span className="text-4xl font-bold tracking-tight">{t.price}</span>
                <span className="text-sm text-slate-500">/ {t.cadence}</span>
              </div>
              <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">{t.blurb}</p>
              <ul className="mt-5 flex-1 space-y-2.5">
                {t.features.map((f) => (
                  <li key={f} className="flex items-start gap-2 text-sm">
                    <span className="mt-0.5 text-brand-600 dark:text-brand-400" aria-hidden>
                      ✓
                    </span>
                    <span className="text-slate-700 dark:text-slate-200">{f}</span>
                  </li>
                ))}
              </ul>
              <div className="mt-6">
                <Button
                  href={t.href}
                  variant={t.featured ? "primary" : "outline"}
                  className="w-full"
                >
                  {t.cta}
                </Button>
              </div>
            </div>
          ))}
        </div>
      </Container>

      {/* Comparison table */}
      <Section>
        <SectionHeading eyebrow="Compare" title="What’s included" align="center" />
        <div className="mt-10 overflow-x-auto">
          <table className="w-full min-w-[640px] border-collapse text-sm">
            <caption className="sr-only">Feature comparison across plans</caption>
            <thead>
              <tr className="border-b border-slate-200 dark:border-slate-800">
                <th scope="col" className="py-3 text-left font-semibold">
                  Capability
                </th>
                {TIERS.map((t) => (
                  <th key={t.name} scope="col" className="px-3 py-3 text-center font-semibold">
                    {t.name}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {MATRIX.map((row) => (
                <tr key={row.label} className="border-b border-slate-100 dark:border-slate-800/60">
                  <th scope="row" className="py-3 text-left font-normal text-slate-700 dark:text-slate-200">
                    {row.label}
                  </th>
                  {row.tiers.map((has, i) => (
                    <td key={i} className="px-3 py-3 text-center">
                      {has ? (
                        <span className="text-brand-600 dark:text-brand-400" aria-label="Included">
                          ✓
                        </span>
                      ) : (
                        <span className="text-slate-300 dark:text-slate-600" aria-label="Not included">
                          —
                        </span>
                      )}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="mt-8 text-center text-sm text-slate-500">
          Questions about a plan?{" "}
          <Link href="/contact" className="font-medium text-brand-600 underline dark:text-brand-400">
            Talk to us
          </Link>{" "}
          or read the{" "}
          <Link href="/faq" className="font-medium text-brand-600 underline dark:text-brand-400">
            FAQ
          </Link>
          .
        </p>
      </Section>
    </>
  );
}
