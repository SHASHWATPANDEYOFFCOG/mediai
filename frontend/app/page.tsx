import Link from "next/link";
import HeroVisual from "@/components/site/HeroVisual";
import Badge from "@/components/ui/Badge";
import Button from "@/components/ui/Button";
import Card from "@/components/ui/Card";
import Container from "@/components/ui/Container";
import Reveal from "@/components/ui/Reveal";
import { Section, SectionHeading } from "@/components/ui/Section";
import { FEATURES, STATS, STEPS, TESTIMONIALS } from "@/lib/content";

const BUILT_ON = ["Docling", "MedGemma", "MedCPT", "MedSigLIP", "Qdrant", "FastAPI", "Next.js"];

export default function HomePage() {
  return (
    <>
      {/* Hero */}
      <Container className="relative">
        <div className="grid items-center gap-12 py-16 sm:py-20 lg:grid-cols-2 lg:gap-8">
          <div className="animate-fade-in">
            <Badge tone="brand">✨ Clinical decision support, done responsibly</Badge>
            <h1 className="mt-5 text-4xl font-bold tracking-tight sm:text-5xl">
              Turn a lab report into{" "}
              <span className="text-brand-600 dark:text-brand-400">insight</span>, with the evidence
              attached.
            </h1>
            <p className="mt-5 max-w-xl text-lg text-slate-600 dark:text-slate-300">
              MediAI extracts lab values, flags abnormalities against age/sex-adjusted ranges,
              reasons about possible conditions, and answers grounded, cited questions — with
              uncertainty on every result.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Button href="/app" size="lg">
                Analyze a report →
              </Button>
              <Button href="/features" size="lg" variant="outline">
                See how it works
              </Button>
            </div>
            <p className="mt-4 text-sm text-slate-500">
              Free to try · runs on CPU · synthetic data only.
            </p>
          </div>

          <div className="lg:pl-6">
            <HeroVisual />
          </div>
        </div>
      </Container>

      {/* Social proof / tech credibility */}
      <div className="border-y border-slate-200 bg-slate-50 py-8 dark:border-slate-800 dark:bg-slate-900/40">
        <Container>
          <p className="text-center text-xs font-semibold uppercase tracking-wide text-slate-400">
            Built on proven open medical AI
          </p>
          <div className="mt-4 flex flex-wrap items-center justify-center gap-x-8 gap-y-3">
            {BUILT_ON.map((name) => (
              <span key={name} className="text-sm font-semibold text-slate-500 dark:text-slate-400">
                {name}
              </span>
            ))}
          </div>
        </Container>
      </div>

      {/* How it works */}
      <Section tone="default">
        <SectionHeading
          eyebrow="How it works"
          title="From upload to answer in four steps"
          intro="Deterministic where it counts, grounded everywhere it matters."
        />
        <div className="mt-12 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {STEPS.map((s, i) => (
            <Reveal key={s.n} delay={i * 80}>
              <Card className="h-full">
                <span className="text-sm font-bold text-brand-500">{s.n}</span>
                <h3 className="mt-2 font-semibold">{s.title}</h3>
                <p className="mt-1.5 text-sm text-slate-600 dark:text-slate-400">{s.body}</p>
              </Card>
            </Reveal>
          ))}
        </div>
      </Section>

      {/* Features preview */}
      <Section tone="muted">
        <SectionHeading
          eyebrow="Capabilities"
          title="Everything a decision-support tool should do"
          intro="Six capabilities, one coherent system — each with uncertainty and evidence built in."
        />
        <div className="mt-12 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map((f, i) => (
            <Reveal key={f.id} delay={(i % 3) * 80}>
              <Card hover className="h-full">
                <div className="text-3xl">{f.icon}</div>
                <h3 className="mt-3 text-lg font-semibold">{f.title}</h3>
                <p className="mt-1 text-sm font-medium text-brand-600 dark:text-brand-400">
                  {f.tagline}
                </p>
                <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">{f.description}</p>
              </Card>
            </Reveal>
          ))}
        </div>
        <div className="mt-10 text-center">
          <Button href="/features" variant="secondary">
            Explore all features
          </Button>
        </div>
      </Section>

      {/* Stats */}
      <Section>
        <div className="grid gap-6 rounded-2xl border border-slate-200 bg-white p-8 sm:grid-cols-2 lg:grid-cols-4 dark:border-slate-800 dark:bg-slate-900">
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

      {/* Testimonials */}
      <Section tone="muted">
        <SectionHeading eyebrow="What it's designed for" title="Built the way a clinical tool should be" />
        <div className="mt-12 grid gap-6 lg:grid-cols-3">
          {TESTIMONIALS.map((t, i) => (
            <Reveal key={t.name} delay={i * 80}>
              <Card className="flex h-full flex-col">
                <p className="flex-1 text-slate-700 dark:text-slate-200">“{t.quote}”</p>
                <div className="mt-5 flex items-center gap-3">
                  <span className="grid h-10 w-10 place-items-center rounded-full bg-brand-100 text-sm font-semibold text-brand-700 dark:bg-brand-900/50 dark:text-brand-300">
                    {t.initials}
                  </span>
                  <div>
                    <p className="text-sm font-semibold">{t.name}</p>
                    <p className="text-xs text-slate-500">{t.role}</p>
                  </div>
                </div>
              </Card>
            </Reveal>
          ))}
        </div>
        <p className="mt-6 text-center text-xs text-slate-400">
          Illustrative personas — MediAI is a research prototype, not a marketed product with real
          users.
        </p>
      </Section>

      {/* CTA band */}
      <Section>
        <div className="overflow-hidden rounded-3xl bg-gradient-to-br from-brand-600 to-emerald-600 px-8 py-14 text-center text-white shadow-xl">
          <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">
            See it on your own report
          </h2>
          <p className="mx-auto mt-3 max-w-xl text-brand-50">
            Upload the bundled sample or a synthetic file and explore flags, reasoning, trends, and
            grounded answers — in your browser, on CPU.
          </p>
          <div className="mt-8 flex flex-wrap justify-center gap-3">
            <Link
              href="/app"
              className="inline-flex min-h-12 items-center justify-center rounded-lg bg-white px-6 font-semibold text-brand-700 shadow-sm transition hover:bg-brand-50"
            >
              Launch the app →
            </Link>
            <Link
              href="/pricing"
              className="inline-flex min-h-12 items-center justify-center rounded-lg border border-white/40 px-6 font-semibold text-white transition hover:bg-white/10"
            >
              View pricing
            </Link>
          </div>
        </div>
      </Section>
    </>
  );
}
