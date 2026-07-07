import type { Metadata } from "next";
import Button from "@/components/ui/Button";
import Container from "@/components/ui/Container";
import Reveal from "@/components/ui/Reveal";
import { Section, SectionHeading } from "@/components/ui/Section";
import { FEATURES } from "@/lib/content";

export const metadata: Metadata = {
  title: "Features",
  description:
    "Parse, flag, reason, cite, trend, and fuse imaging — six capabilities with uncertainty and evidence built into every result.",
};

export default function FeaturesPage() {
  return (
    <>
      <Container>
        <div className="mx-auto max-w-3xl py-16 text-center sm:py-20">
          <p className="text-sm font-semibold uppercase tracking-wide text-brand-600 dark:text-brand-400">
            Features
          </p>
          <h1 className="mt-2 text-4xl font-bold tracking-tight sm:text-5xl">
            One coherent system, six capabilities
          </h1>
          <p className="mt-5 text-lg text-slate-600 dark:text-slate-300">
            Each capability is deterministic where it should be and grounded everywhere it matters —
            with an explicit way to say “I don’t know”.
          </p>
        </div>
      </Container>

      <div className="border-t border-slate-200 dark:border-slate-800">
        {FEATURES.map((f, i) => (
          <div
            key={f.id}
            id={f.id}
            className={i % 2 === 1 ? "bg-slate-50 dark:bg-slate-900/40" : ""}
          >
            <Container>
              <div className="grid items-center gap-10 py-16 lg:grid-cols-2">
                <Reveal className={i % 2 === 1 ? "lg:order-2" : ""}>
                  <div className="flex aspect-[4/3] items-center justify-center rounded-2xl border border-slate-200 bg-gradient-to-br from-brand-50 to-emerald-50 dark:border-slate-800 dark:from-brand-950/40 dark:to-emerald-950/30">
                    <span className="text-7xl" aria-hidden>
                      {f.icon}
                    </span>
                  </div>
                </Reveal>
                <Reveal delay={80}>
                  <p className="text-sm font-semibold uppercase tracking-wide text-brand-600 dark:text-brand-400">
                    {f.tagline}
                  </p>
                  <h2 className="mt-2 text-2xl font-bold tracking-tight sm:text-3xl">{f.title}</h2>
                  <p className="mt-4 text-slate-600 dark:text-slate-300">{f.description}</p>
                  <ul className="mt-5 space-y-2">
                    {f.bullets.map((b) => (
                      <li key={b} className="flex items-start gap-2 text-sm">
                        <span className="mt-0.5 text-brand-600 dark:text-brand-400" aria-hidden>
                          ✓
                        </span>
                        <span className="text-slate-700 dark:text-slate-200">{b}</span>
                      </li>
                    ))}
                  </ul>
                </Reveal>
              </div>
            </Container>
          </div>
        ))}
      </div>

      <Section tone="brand">
        <SectionHeading
          title="Ready to see it on a real report?"
          intro="Upload a synthetic file and watch all six work together."
        />
        <div className="mt-8 flex justify-center gap-3">
          <Button href="/app" size="lg">
            Launch the app
          </Button>
          <Button href="/pricing" size="lg" variant="outline">
            Compare plans
          </Button>
        </div>
      </Section>
    </>
  );
}
