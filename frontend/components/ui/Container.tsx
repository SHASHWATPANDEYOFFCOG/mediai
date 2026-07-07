import type { ReactNode } from "react";

// Centered content column with responsive gutters. One source of truth for page width.
export default function Container({
  children,
  className = "",
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <div className={`mx-auto w-full max-w-container px-5 sm:px-6 lg:px-8 ${className}`}>
      {children}
    </div>
  );
}
