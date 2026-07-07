import type { ReactNode } from "react";

// Surface primitive. `hover` adds a subtle lift for interactive cards.
export default function Card({
  children,
  className = "",
  hover = false,
  as: Tag = "div",
}: {
  children: ReactNode;
  className?: string;
  hover?: boolean;
  as?: "div" | "article" | "li";
}) {
  const hoverCls = hover
    ? "transition-all duration-200 hover:-translate-y-0.5 hover:shadow-lg hover:border-brand-300 dark:hover:border-brand-700"
    : "";
  return (
    <Tag
      className={`rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900 ${hoverCls} ${className}`}
    >
      {children}
    </Tag>
  );
}
