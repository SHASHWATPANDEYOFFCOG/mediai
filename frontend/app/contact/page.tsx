"use client";

import { useState } from "react";
import Button from "@/components/ui/Button";
import Card from "@/components/ui/Card";
import Container from "@/components/ui/Container";
import { Field, Input, Select, Textarea } from "@/components/ui/Field";

interface Errors {
  name?: string;
  email?: string;
  topic?: string;
  message?: string;
}

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

const INFO = [
  { icon: "✉️", label: "Email", value: "hello@mediai.example", href: "mailto:hello@mediai.example" },
  { icon: "📍", label: "Location", value: "Remote-first · Bengaluru, IN", href: null },
  { icon: "🕑", label: "Hours", value: "Mon–Fri, 9:00–18:00 IST", href: null },
];

export default function ContactPage() {
  const [values, setValues] = useState({ name: "", email: "", org: "", topic: "", message: "" });
  const [errors, setErrors] = useState<Errors>({});
  const [sent, setSent] = useState(false);

  function set<K extends keyof typeof values>(key: K, v: string) {
    setValues((prev) => ({ ...prev, [key]: v }));
    if (errors[key as keyof Errors]) setErrors((e) => ({ ...e, [key]: undefined }));
  }

  function validate(): Errors {
    const e: Errors = {};
    if (values.name.trim().length < 2) e.name = "Please enter your name.";
    if (!EMAIL_RE.test(values.email)) e.email = "Enter a valid email address.";
    if (!values.topic) e.topic = "Please choose a topic.";
    if (values.message.trim().length < 10) e.message = "Tell us a little more (10+ characters).";
    return e;
  }

  function onSubmit(ev: React.FormEvent) {
    ev.preventDefault();
    const e = validate();
    setErrors(e);
    if (Object.keys(e).length === 0) {
      // Demo: no backend endpoint — acknowledge locally.
      setSent(true);
    }
  }

  return (
    <Container>
      <div className="mx-auto max-w-2xl py-16 text-center sm:py-20">
        <p className="text-sm font-semibold uppercase tracking-wide text-brand-600 dark:text-brand-400">
          Contact
        </p>
        <h1 className="mt-2 text-4xl font-bold tracking-tight sm:text-5xl">Let’s talk</h1>
        <p className="mt-5 text-lg text-slate-600 dark:text-slate-300">
          Questions about the approach, a deployment, or a collaboration? Send a note — we read
          every message.
        </p>
      </div>

      <div className="grid gap-8 pb-20 lg:grid-cols-3">
        {/* Form */}
        <div className="lg:col-span-2">
          <Card>
            {sent ? (
              <div className="py-8 text-center" role="status">
                <div className="text-4xl">✅</div>
                <h2 className="mt-3 text-xl font-semibold">Thanks, {values.name.split(" ")[0]}!</h2>
                <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">
                  This demo doesn’t send email, but your message validated correctly. We’d get back
                  to you within one business day.
                </p>
                <Button
                  className="mt-6"
                  variant="outline"
                  onClick={() => {
                    setSent(false);
                    setValues({ name: "", email: "", org: "", topic: "", message: "" });
                  }}
                >
                  Send another
                </Button>
              </div>
            ) : (
              <form onSubmit={onSubmit} noValidate className="space-y-5">
                <div className="grid gap-5 sm:grid-cols-2">
                  <Field label="Name" htmlFor="name" required error={errors.name}>
                    <Input
                      id="name"
                      value={values.name}
                      onChange={(e) => set("name", e.target.value)}
                      error={!!errors.name}
                      autoComplete="name"
                      aria-invalid={!!errors.name}
                    />
                  </Field>
                  <Field label="Email" htmlFor="email" required error={errors.email}>
                    <Input
                      id="email"
                      type="email"
                      value={values.email}
                      onChange={(e) => set("email", e.target.value)}
                      error={!!errors.email}
                      autoComplete="email"
                      aria-invalid={!!errors.email}
                    />
                  </Field>
                </div>

                <div className="grid gap-5 sm:grid-cols-2">
                  <Field label="Organization" htmlFor="org">
                    <Input
                      id="org"
                      value={values.org}
                      onChange={(e) => set("org", e.target.value)}
                      autoComplete="organization"
                    />
                  </Field>
                  <Field label="Topic" htmlFor="topic" required error={errors.topic}>
                    <Select
                      id="topic"
                      value={values.topic}
                      onChange={(e) => set("topic", e.target.value)}
                      error={!!errors.topic}
                      aria-invalid={!!errors.topic}
                    >
                      <option value="">Choose one…</option>
                      <option value="demo">Product demo</option>
                      <option value="deployment">Deployment / platform</option>
                      <option value="research">Research collaboration</option>
                      <option value="other">Something else</option>
                    </Select>
                  </Field>
                </div>

                <Field label="Message" htmlFor="message" required error={errors.message}>
                  <Textarea
                    id="message"
                    rows={5}
                    value={values.message}
                    onChange={(e) => set("message", e.target.value)}
                    error={!!errors.message}
                    aria-invalid={!!errors.message}
                    placeholder="How can we help?"
                  />
                </Field>

                <div className="flex items-center justify-between gap-4">
                  <p className="text-xs text-slate-400">
                    Please don’t include real patient information.
                  </p>
                  <Button type="submit">Send message</Button>
                </div>
              </form>
            )}
          </Card>
        </div>

        {/* Info */}
        <aside className="space-y-4">
          <Card>
            <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-400">
              Reach us
            </h2>
            <ul className="mt-4 space-y-4">
              {INFO.map((it) => (
                <li key={it.label} className="flex items-start gap-3">
                  <span className="text-xl" aria-hidden>
                    {it.icon}
                  </span>
                  <div>
                    <p className="text-xs text-slate-400">{it.label}</p>
                    {it.href ? (
                      <a
                        href={it.href}
                        className="text-sm font-medium text-brand-600 hover:underline dark:text-brand-400"
                      >
                        {it.value}
                      </a>
                    ) : (
                      <p className="text-sm font-medium">{it.value}</p>
                    )}
                  </div>
                </li>
              ))}
            </ul>
          </Card>
          <Card>
            <h2 className="text-sm font-semibold">Prefer to explore first?</h2>
            <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">
              Try the app on the bundled sample — no signup needed.
            </p>
            <Button href="/app" variant="outline" className="mt-4 w-full">
              Launch the app
            </Button>
          </Card>
        </aside>
      </div>
    </Container>
  );
}
