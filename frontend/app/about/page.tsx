import type { Metadata } from "next";
import Button from "@/components/ui/Button";
import Card from "@/components/ui/Card";
import Container from "@/components/ui/Container";
import Reveal from "@/components/ui/Reveal";
import { Section, SectionHeading } from "@/components/ui/Section";
import { STATS, TEAM, VALUES } from "@/lib/content";

export const metadata: Metadata = {
  title: "About",
  description:
    "MediAI's mission: make clinical decision support that shows its evidence, quantifies its uncertainty, and knows when to abstain.",
};

export default function AboutPage() {
  return (
    <>
      <Container>
        <div className="mx-auto max-w-3xl py-16 text-center sm:py-20">
          <p className="text-sm font-semibold uppercase tracking-wide text-brand-600 dark:text-brand-400">
            About MediAI
          </p>
          <h1 className="mt-2 text-4xl font-bold tracking-tight sm:text-5xl">
            Decision support you can actually trust
          </h1>
          <p className="mt-5 text-lg text-slate-600 dark:text-slate-300">
            Most medical AI hands you an answer. MediAI hands you an answer, the evidence behind it,
            a confidence — and an honest “insufficient evidence” when that’s the truth.
          </p>
        </div>
      </Container>

      {/* Mission / story */}
      <Section tone="muted">
        <div className="grid gap-10 lg:grid-cols-2 lg:gap-16">
          <Reveal>
            <h2 className="text-2xl font-bold tracking-tight">Our mission</h2>
            <p className="mt-4 text-slate-600 dark:text-slate-300">
              Turn raw clinical documents into structured, explainable, evidence-grounded support —
              without pretending to be a doctor. Every result carries uncertainty and a disclaimer,
              and a clinician is always in the loop.
            </p>
            <p className="mt-4 text-slate-600 dark:text-slate-300">
              We build deterministic components where correctness and testability matter (extraction,
              flagging, interop) and add models only where they earn their keep (reasoning,
              retrieval, imaging) — always behind clean interfaces so the stack can evolve safely.
            </p>
          </Reveal>
          <Reveal delay={80}>
            <h2 className="text-2xl font-bold tracking-tight">Why it exists</h2>
            <p className="mt-4 text-slate-600 dark:text-slate-300">
              A lab report is dense and easy to misread. MediAI makes each value legible against the
              right reference range, connects patterns to possible conditions with citations, and
              answers follow-up questions from a cited knowledge base — so the reasoning is
              inspectable, not a black box.
            </p>
            <p className="mt-4 text-slate-600 dark:text-slate-300">
              It runs on a laptop today and scales to a GPU-backed, multi-tenant platform when the
              time comes — the same code, a config flag away.
            </p>
          </Reveal>
        </div>
      </Section>

      {/* Values */}
      <Section>
        <SectionHeading eyebrow="Principles" title="What we won’t compromise on" />
        <div className="mt-12 grid gap-6 sm:grid-cols-2">
          {VALUES.map((v, i) => (
            <Reveal key={v.title} delay={(i % 2) * 80}>
              <Card className="h-full">
                <div className="text-3xl">{v.icon}</div>
                <h3 className="mt-3 text-lg font-semibold">{v.title}</h3>
                <p className="mt-1.5 text-sm text-slate-600 dark:text-slate-400">{v.body}</p>
              </Card>
            </Reveal>
          ))}
        </div>
      </Section>

      {/* Stats band */}
      <Section tone="muted">
        <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {STATS.map((s) => (
            <div key={s.label} className="text-center">
              <div className="text-4xl font-bold tracking-tight text-brand-600 dark:text-brand-400">
                {s.value}
              </div>
              <div className="mt-1 text-sm text-slate-500">{s.label}</div>
            </div>
          ))}
        </div>
      </Section>

      {/* Team */}
      <Section>
        <SectionHeading
          eyebrow="Team"
          title="The disciplines behind MediAI"
          intro="A small, cross-functional effort spanning ML, clinical safety, and platform engineering."
        />
        <div className="mt-12 grid gap-6 sm:grid-cols-3">
          {TEAM.map((m, i) => (
            <Reveal key={m.name} delay={i * 80}>
              <Card className="h-full text-center">
                <span className="mx-auto grid h-16 w-16 place-items-center rounded-full bg-brand-100 text-lg font-bold text-brand-700 dark:bg-brand-900/50 dark:text-brand-300">
                  {m.initials}
                </span>
                <h3 className="mt-4 font-semibold">{m.name}</h3>
                <p className="text-sm text-brand-600 dark:text-brand-400">{m.role}</p>
                <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">{m.blurb}</p>
              </Card>
            </Reveal>
          ))}
        </div>
      </Section>

      {/* Trust / CTA */}
      <Section tone="muted">
        <div className="rounded-2xl border border-amber-200 bg-amber-50 p-8 text-center dark:border-amber-900/50 dark:bg-amber-950/30">
          <h2 className="text-2xl font-bold tracking-tight text-amber-900 dark:text-amber-100">
            A word on safety
          </h2>
          <p className="mx-auto mt-3 max-w-2xl text-amber-900/90 dark:text-amber-200/90">
            MediAI is a research prototype built and demonstrated on synthetic and de-identified
            data. It is not an FDA-cleared medical device and must not be used for real diagnosis or
            treatment decisions. Reference ranges and knowledge are illustrative. Always consult a
            qualified clinician.
          </p>
          <div className="mt-6 flex justify-center gap-3">
            <Button href="/contact">Get in touch</Button>
            <Button href="/app" variant="outline">
              Try the app
            </Button>
          </div>
        </div>
      </Section>
    </>
  );
}
