import type { InputHTMLAttributes, ReactNode, SelectHTMLAttributes, TextareaHTMLAttributes } from "react";

const CONTROL =
  "w-full rounded-lg border bg-white px-3.5 py-2.5 text-sm text-slate-900 shadow-sm transition placeholder:text-slate-400 " +
  "dark:bg-slate-900 dark:text-slate-100 dark:placeholder:text-slate-500";

function border(error?: boolean) {
  return error
    ? "border-red-400 focus-visible:ring-red-500 dark:border-red-600"
    : "border-slate-300 dark:border-slate-700";
}

// Label + control + hint/error wrapper. `htmlFor` ties the label to the control for a11y.
export function Field({
  label,
  htmlFor,
  required,
  hint,
  error,
  children,
}: {
  label: string;
  htmlFor: string;
  required?: boolean;
  hint?: string;
  error?: string | null;
  children: ReactNode;
}) {
  return (
    <div>
      <label htmlFor={htmlFor} className="block text-sm font-medium text-slate-800 dark:text-slate-100">
        {label}
        {required ? (
          <span className="text-red-600" aria-hidden>
            {" "}
            *
          </span>
        ) : (
          <span className="font-normal text-slate-400"> (optional)</span>
        )}
      </label>
      <div className="mt-1.5">{children}</div>
      {error ? (
        <p className="mt-1 text-xs text-red-600 dark:text-red-400" role="alert">
          {error}
        </p>
      ) : (
        hint && <p className="mt-1 text-xs text-slate-400">{hint}</p>
      )}
    </div>
  );
}

export function Input({
  error,
  className = "",
  ...props
}: InputHTMLAttributes<HTMLInputElement> & { error?: boolean }) {
  return <input className={`${CONTROL} ${border(error)} ${className}`} {...props} />;
}

export function Textarea({
  error,
  className = "",
  ...props
}: TextareaHTMLAttributes<HTMLTextAreaElement> & { error?: boolean }) {
  return <textarea className={`${CONTROL} ${border(error)} ${className}`} {...props} />;
}

// Solid bg + explicit text color so the native option list is always readable
// (fixes the "only unspecified visible" dark-mode dropdown bug).
export function Select({
  error,
  className = "",
  children,
  ...props
}: SelectHTMLAttributes<HTMLSelectElement> & { error?: boolean }) {
  return (
    <select className={`${CONTROL} ${border(error)} appearance-none ${className}`} {...props}>
      {children}
    </select>
  );
}
