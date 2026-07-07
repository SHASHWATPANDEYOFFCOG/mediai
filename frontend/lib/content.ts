// Single source of truth for marketing copy — real, coherent content (no lorem ipsum),
// imported by the Home, Features, Pricing, About, and FAQ pages so the language stays consistent.

export interface Feature {
  id: string;
  icon: string;
  title: string;
  tagline: string;
  description: string;
  bullets: string[];
}

export const FEATURES: Feature[] = [
  {
    id: "extract",
    icon: "📄",
    title: "Parse & extract",
    tagline: "From messy document to structured data.",
    description:
      "Docling reads PDFs, scanned images, and free text. Deterministic rules pull lab values, normalize units to a canonical form, and map each result to its LOINC code.",
    bullets: ["Text + tables, scanned or digital", "Unit normalization (e.g. g/L → g/dL)", "LOINC-coded, auditable output"],
  },
  {
    id: "flag",
    icon: "📊",
    title: "Flag vs reference",
    tagline: "Age- and sex-adjusted, stored as data.",
    description:
      "Every value is checked against reference ranges that live in a versioned data file — never hardcoded — so each result gets a clear delta, a color-coded flag, and an honest 'unknown' when context is missing.",
    bullets: ["27+ analytes with cited ranges", "Signed delta + band position", "Explicit abstention, never a bare label"],
  },
  {
    id: "reason",
    icon: "🧠",
    title: "Reason about conditions",
    tagline: "Differentials with calibrated confidence.",
    description:
      "Flagged labs map to candidate conditions, each grounded in the exact values that triggered it, with a likelihood band, urgency flag, and calibrated confidence. Dual patient- and clinician-facing summaries.",
    bullets: ["Evidence-linked differentials", "Urgency + calibrated confidence", "MedGemma-ready on a GPU"],
  },
  {
    id: "cite",
    icon: "📚",
    title: "Grounded, cited answers",
    tagline: "Only from sources — or it says so.",
    description:
      "Ask questions and get answers built only from a cited medical knowledge base via hybrid retrieval (dense + BM25 + reciprocal rank fusion + rerank). Out-of-scope questions abstain rather than guess.",
    bullets: ["Citations with source + snapshot date", "Faithfulness score on every answer", "Abstains on out-of-domain questions"],
  },
  {
    id: "trends",
    icon: "📈",
    title: "Trends & assistant",
    tagline: "Longitudinal insight, agentic help.",
    description:
      "Reports for the same patient become a trend line judged against the normal band, plus an agentic assistant that routes each question to the right tool and shows its work.",
    bullets: ["Direction judged vs the reference band", "Transparent tool-use trace", "Follow-up Q&A grounded in the report"],
  },
  {
    id: "multimodal",
    icon: "🩻",
    title: "Multimodal",
    tagline: "Images that fuse with the labs.",
    description:
      "Upload an X-ray or ECG: on CPU, MediAI reports non-diagnostic quality metrics and abstains; with a GPU, MedSigLIP + Grad-CAM add findings that fuse with the lab reasoning.",
    bullets: ["Honest abstention on CPU", "MedSigLIP + Grad-CAM on GPU", "Image + labs fused into one view"],
  },
];

export interface Step {
  n: string;
  title: string;
  body: string;
}

export const STEPS: Step[] = [
  { n: "01", title: "Upload a report", body: "Drop in a lab PDF, discharge summary, radiology text, or a scanned image. Synthetic or de-identified data only." },
  { n: "02", title: "Extract & flag", body: "MediAI pulls lab values, normalizes units, maps LOINC, and flags each against age/sex-adjusted ranges with a clear delta." },
  { n: "03", title: "Reason & cite", body: "Get possible conditions grounded in the exact labs, plus cited answers to your questions — or an honest 'insufficient evidence'." },
  { n: "04", title: "Trend & act", body: "Track values over time, ask follow-ups, add imaging, and export to FHIR/HL7 for the record. Always confirm with a clinician." },
];

export interface Stat {
  value: string;
  label: string;
}

export const STATS: Stat[] = [
  { value: "6", label: "phases, end to end" },
  { value: "27+", label: "analytes with cited ranges" },
  { value: "100%", label: "answers cited — or it abstains" },
  { value: "CPU", label: "ready · GPU-optional" },
];

export interface Testimonial {
  quote: string;
  name: string;
  role: string;
  initials: string;
}

// Illustrative personas — MediAI is a research prototype, not a marketed product with real users.
export const TESTIMONIALS: Testimonial[] = [
  {
    quote:
      "What I want from a support tool is exactly this: it shows the evidence, gives a confidence, and abstains when it doesn't know. No black boxes.",
    name: "Dr. Ana Mehta",
    role: "Internal Medicine (illustrative)",
    initials: "AM",
  },
  {
    quote:
      "Being able to see a value against its age/sex band with a delta — and a citation for the range — makes results explainable to patients in seconds.",
    name: "Jordan Lee, PA-C",
    role: "Primary Care (illustrative)",
    initials: "JL",
  },
  {
    quote:
      "It runs on my laptop, then the same interfaces light up the GPU models. That's the right way to build a clinical prototype.",
    name: "Priya Raman",
    role: "ML Engineer (illustrative)",
    initials: "PR",
  },
];

export interface Tier {
  name: string;
  price: string;
  cadence: string;
  blurb: string;
  cta: string;
  href: string;
  featured?: boolean;
  features: string[];
}

export const TIERS: Tier[] = [
  {
    name: "Research",
    price: "$0",
    cadence: "forever",
    blurb: "For portfolios, learning, and evaluation on synthetic data.",
    cta: "Launch the app",
    href: "/app",
    features: [
      "Parse · extract · flag",
      "Reasoning + grounded Q&A (CPU)",
      "Trends & agentic assistant",
      "FHIR / HL7 export",
      "Runs fully on CPU",
    ],
  },
  {
    name: "Clinic",
    price: "$0",
    cadence: "demo tier",
    blurb: "Everything in Research, plus the GPU model stack, wired and ready.",
    cta: "Talk to us",
    href: "/contact",
    featured: true,
    features: [
      "Everything in Research",
      "MedGemma reasoning (vLLM)",
      "MedCPT retrieval + cross-encoder",
      "MedSigLIP + Grad-CAM imaging",
      "Confidence calibration",
      "Priority support",
    ],
  },
  {
    name: "Enterprise",
    price: "Custom",
    cadence: "contact us",
    blurb: "Multi-tenant platform with the compliance and infra to match.",
    cta: "Contact sales",
    href: "/contact",
    features: [
      "Everything in Clinic",
      "Multi-tenant + SSO/RBAC",
      "Append-only audit + right-to-erasure",
      "Kubernetes + GPU autoscaling",
      "Terraform IaC + on-prem/VPC",
      "Compliance review support",
    ],
  },
];

export interface FaqItem {
  q: string;
  a: string;
}

export const FAQS: FaqItem[] = [
  {
    q: "Is MediAI a medical device?",
    a: "No. MediAI is a research/portfolio prototype for clinical decision support on synthetic and de-identified data. It is not FDA-cleared and must not be used for real diagnosis or patient management. Every result carries a disclaimer.",
  },
  {
    q: "Does it need a GPU?",
    a: "No. Every phase runs on a CPU-only laptop with deterministic defaults. The heavier medical models (MedGemma, MedCPT, MedSigLIP) are wired behind the same interfaces and activate on a GPU via a config flag — nothing to rewrite.",
  },
  {
    q: "How does it avoid making things up?",
    a: "Grounding and abstention are structural. Lab extraction is rule-based and only emits values it recognizes. Answers come only from retrieved, cited sources or return 'insufficient evidence'. Reasoning lists the exact labs behind each suggestion and can abstain.",
  },
  {
    q: "What about privacy and PHI?",
    a: "All processing is local — no PHI is sent to third-party APIs. A de-identification pass runs on ingest, and the platform tier adds multi-tenant isolation, an append-only audit log, and right-to-erasure. Use synthetic or de-identified data only.",
  },
  {
    q: "Which reference ranges does it use?",
    a: "Age- and sex-adjusted ranges stored as a versioned data file with sources and a snapshot date — editing that file changes behavior without a code change. The bundled ranges are demonstration values, not clinically validated.",
  },
  {
    q: "Can I export results to my systems?",
    a: "Yes. Any report can be exported as a FHIR R4 Bundle (DiagnosticReport + Observations) or an HL7 v2 ORU message, so results can flow into an EHR or LIS.",
  },
  {
    q: "What models power it?",
    a: "Docling for parsing; a rule engine plus MedGemma 1.5 for reasoning; MedCPT + BM25 + rerank for retrieval; MedSigLIP for imaging. Every choice is recorded with its benchmark and license in the project's MODEL_CHOICES log.",
  },
  {
    q: "How do I try it?",
    a: "Click 'Launch app', upload the bundled sample report (or your own synthetic file), and explore the tabs. Reuse a patient ID across uploads to unlock longitudinal trends.",
  },
];

export interface Value {
  icon: string;
  title: string;
  body: string;
}

export const VALUES: Value[] = [
  { icon: "🛡️", title: "Safety first", body: "Decision support, never diagnosis. Confidence, abstention, and a disclaimer on every surface — by design, not as an afterthought." },
  { icon: "🔎", title: "Evidence-grounded", body: "Every clinical claim points to something: a flagged lab, a cited source, a reference range. If the evidence isn't there, MediAI says so." },
  { icon: "🔬", title: "Deterministic where it counts", body: "Numeric extraction and flagging are rule-based — safer, testable, and auditable. Models are added only where they earn their keep." },
  { icon: "🔒", title: "Privacy by design", body: "Local processing, de-identification on ingest, multi-tenant isolation, audit logs, and right-to-erasure. No PHI leaves the box." },
];

export interface TeamMember {
  name: string;
  role: string;
  initials: string;
  blurb: string;
}

export const TEAM: TeamMember[] = [
  { name: "Engineering", role: "ML + Full-stack", initials: "EN", blurb: "Builds the parsing, reasoning, and retrieval pipelines behind clean, swappable interfaces." },
  { name: "Clinical Advisory", role: "Safety & validation", initials: "CA", blurb: "Guards the framing: decision support, uncertainty, citations, and clinician-in-the-loop." },
  { name: "Platform", role: "Infra & compliance", initials: "PL", blurb: "Owns multi-tenant deployment, audit, privacy, and the CPU-first / GPU-optional architecture." },
];
