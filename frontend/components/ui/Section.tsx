import type { ReactNode } from "react";
import Container from "./Container";

// Vertical rhythm wrapper. `tone` sets an optional tinted background band.
export function Section({
  children,
  className = "",
  tone = "default",
  id,
}: {
  children: ReactNode;
  className?: string;
  tone?: "default" | "muted" | "brand";
  id?: string;
}) {
  const bg =
    tone === "muted"
      ? "bg-slate-50 dark:bg-slate-900/40"
      : tone === "brand"
        ? "bg-brand-50 dark:bg-brand-950/30"
        : "";
  return (
    <section id={id} className={`py-16 sm:py-20 ${bg} ${className}`}>
      <Container>{children}</Container>
    </section>
  );
}

// Consistent eyebrow + heading + intro for a section header.
export function SectionHeading({
  eyebrow,
  title,
  intro,
  align = "center",
}: {
  eyebrow?: string;
  title: string;
  intro?: string;
  align?: "center" | "left";
}) {
  const alignCls = align === "center" ? "mx-auto text-center" : "text-left";
  return (
    <div className={`max-w-2xl ${alignCls}`}>
      {eyebrow && (
        <p className="text-sm font-semibold uppercase tracking-wide text-brand-600 dark:text-brand-400">
          {eyebrow}
        </p>
      )}
      <h2 className="mt-2 text-3xl font-bold tracking-tight sm:text-4xl">{title}</h2>
      {intro && <p className="mt-4 text-lg text-slate-600 dark:text-slate-300">{intro}</p>}
    </div>
  );
}
