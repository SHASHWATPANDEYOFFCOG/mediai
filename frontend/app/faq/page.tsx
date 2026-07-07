import type { Metadata } from "next";
import Link from "next/link";
import Button from "@/components/ui/Button";
import Container from "@/components/ui/Container";
import { Section } from "@/components/ui/Section";
import { FAQS } from "@/lib/content";

export const metadata: Metadata = {
  title: "FAQ",
  description: "Answers about safety, GPUs, grounding, privacy, reference ranges, and export.",
};

export default function FaqPage() {
  return (
    <>
      <Container>
        <div className="mx-auto max-w-2xl py-16 text-center sm:py-20">
          <p className="text-sm font-semibold uppercase tracking-wide text-brand-600 dark:text-brand-400">
            FAQ
          </p>
          <h1 className="mt-2 text-4xl font-bold tracking-tight sm:text-5xl">
            Questions, answered
          </h1>
          <p className="mt-5 text-lg text-slate-600 dark:text-slate-300">
            The things people ask most about how MediAI works — and where its limits are.
          </p>
        </div>
      </Container>

      <Container>
        <div className="mx-auto max-w-3xl divide-y divide-slate-200 rounded-2xl border border-slate-200 bg-white dark:divide-slate-800 dark:border-slate-800 dark:bg-slate-900">
          {FAQS.map((item) => (
            <details key={item.q} className="group px-6">
              <summary className="flex cursor-pointer list-none items-center justify-between gap-4 py-5 text-left font-medium marker:content-none">
                <span>{item.q}</span>
                <span
                  className="grid h-7 w-7 shrink-0 place-items-center rounded-full bg-slate-100 text-slate-500 transition-transform group-open:rotate-45 dark:bg-slate-800"
                  aria-hidden
                >
                  +
                </span>
              </summary>
              <p className="pb-5 text-sm text-slate-600 dark:text-slate-400">{item.a}</p>
            </details>
          ))}
        </div>
      </Container>

      <Section>
        <div className="mx-auto max-w-2xl rounded-2xl border border-slate-200 bg-slate-50 p-8 text-center dark:border-slate-800 dark:bg-slate-900/50">
          <h2 className="text-xl font-semibold">Still have a question?</h2>
          <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">
            We’re happy to go deeper on the architecture, safety, or a deployment.
          </p>
          <div className="mt-5 flex justify-center gap-3">
            <Button href="/contact">Contact us</Button>
            <Link
              href="/app"
              className="inline-flex min-h-11 items-center justify-center rounded-lg px-5 text-sm font-medium text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
            >
              Or just try it →
            </Link>
          </div>
        </div>
      </Section>
    </>
  );
}
