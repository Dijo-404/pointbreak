import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode, SelectHTMLAttributes } from "react";
import Link from "next/link";
import { Mark } from "./Mark";

export function cx(...parts: Array<string | false | null | undefined>) {
  return parts.filter(Boolean).join(" ");
}

type Variant = "primary" | "secondary" | "ghost" | "danger";

const variants: Record<Variant, string> = {
  primary: "bg-ink text-paper not-disabled:hover:bg-ink/85",
  secondary: "border border-line-strong text-ink not-disabled:hover:border-ink/30 not-disabled:hover:bg-surface-3",
  ghost: "text-mute not-disabled:hover:bg-ink/5 not-disabled:hover:text-ink",
  danger: "bg-bad text-paper not-disabled:hover:bg-bad/85",
};

const base =
  "inline-flex h-10 items-center justify-center gap-2 whitespace-nowrap rounded-lg px-3.5 text-sm font-medium transition-colors disabled:opacity-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink";

export const buttonClass = (variant: Variant = "primary") => cx(base, variants[variant]);

export function Button({
  variant = "primary",
  className,
  ...rest
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant }) {
  return <button className={cx(buttonClass(variant), className)} {...rest} />;
}

export function ButtonLink({
  href,
  variant = "primary",
  className,
  children,
}: {
  href: string;
  variant?: Variant;
  className?: string;
  children: ReactNode;
}) {
  return (
    <Link href={href} className={cx(buttonClass(variant), className)}>
      {children}
    </Link>
  );
}

export function Card({ className, children }: { className?: string; children: ReactNode }) {
  return <div className={cx("rounded-xl border border-line bg-card p-5", className)}>{children}</div>;
}

export function Badge({
  tone = "neutral",
  children,
}: {
  tone?: "neutral" | "good" | "bad" | "warn" | "accent";
  children: ReactNode;
}) {
  const tones = {
    neutral: "bg-ink/8 text-mute",
    good: "bg-ink/12 text-ink",
    bad: "bg-bad/12 text-bad",
    warn: "bg-warn/12 text-warn",
    accent: "bg-ink/12 text-ink",
  };
  return (
    <span className={cx("inline-flex items-center rounded-md px-2 py-0.5 text-xs font-medium", tones[tone])}>
      {children}
    </span>
  );
}

export function Field({ label, hint, children }: { label: string; hint?: string; children: ReactNode }) {
  return (
    <label className="block">
      <span className="mb-1 block text-sm font-medium">{label}</span>
      {children}
      {hint ? <span className="mt-1 block text-xs text-mute">{hint}</span> : null}
    </label>
  );
}

const field =
  "h-10 w-full rounded-lg border border-line bg-card px-3 py-2 text-sm text-ink outline-none focus:border-ink focus:ring-2 focus:ring-ink/40 aria-invalid:border-bad aria-invalid:focus:border-bad aria-invalid:focus:ring-bad/40";

export function Input({ className, ...rest }: InputHTMLAttributes<HTMLInputElement>) {
  return <input className={cx(field, className)} {...rest} />;
}

export function Select({ className, ...rest }: SelectHTMLAttributes<HTMLSelectElement>) {
  return <select className={cx(field, className)} {...rest} />;
}

export function Stat({ label, value, sub }: { label: string; value: ReactNode; sub?: ReactNode }) {
  return (
    <div className="rounded-xl border border-line bg-card p-4">
      <div className="eyebrow">{label}</div>
      <div className="font-display tabnum mt-1 text-3xl">{value}</div>
      {sub ? <div className="mt-0.5 text-xs text-mute">{sub}</div> : null}
    </div>
  );
}

export function PageHeader({ title, lead, actions }: { title: string; lead?: string; actions?: ReactNode }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 className="font-display text-3xl">{title}</h1>
        {lead ? <p className="mt-1 max-w-2xl text-sm text-mute">{lead}</p> : null}
      </div>
      {actions}
    </div>
  );
}

export function Notice({
  tone = "neutral",
  role,
  children,
}: {
  tone?: "neutral" | "bad" | "good" | "warn";
  role?: string;
  children: ReactNode;
}) {
  const tones = {
    neutral: "border-line bg-card text-ink",
    bad: "border-bad/30 bg-bad/5 text-bad",
    good: "border-line bg-card text-ink",
    warn: "border-warn/30 bg-warn/5 text-warn",
  };
  return (
    <div role={role ?? (tone === "bad" ? "alert" : undefined)} className={cx("rounded-lg border px-4 py-3 text-sm", tones[tone])}>
      {children}
    </div>
  );
}

export function Eyebrow({ children, className }: { children: ReactNode; className?: string }) {
  return <div className={cx("eyebrow", className)}>{children}</div>;
}

export function Fig({ children }: { children: ReactNode }) {
  return (
    <div className="fig">{children}</div>
  );
}

export function Frame({ className, children }: { className?: string; children: ReactNode }) {
  return <div className={cx("frame rounded-xl p-5", className)}>{children}</div>;
}

export function Logo({ className }: { className?: string }) {
  return (
    <span data-logo className={cx("inline-flex items-center gap-[0.5em] font-medium", className)}>
      <Mark className="size-[1.35em]" />
      <span className="font-pixel">Pointbreak</span>
    </span>
  );
}

export function Kbd({ children }: { children: ReactNode }) {
  return <kbd className="rounded border border-line-strong bg-surface-2 px-1.5 py-0.5 font-mono text-xs text-mute">{children}</kbd>;
}

export function Segmented<T extends string>({
  value,
  options,
  onChange,
  label,
}: {
  value: T;
  options: Array<{ value: T; label: string }>;
  onChange: (value: T) => void;
  label: string;
}) {
  return (
    <div role="group" aria-label={label} data-no-lens className="inline-flex rounded-lg border border-line bg-card p-0.5">
      {options.map((option) => (
        <button
          key={option.value}
          type="button"
          aria-pressed={option.value === value}
          onClick={() => onChange(option.value)}
          className={cx(
            "min-h-9 rounded-md px-3 text-sm transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink",
            option.value === value ? "bg-surface-3 text-ink" : "text-mute hover:text-ink",
          )}
        >
          {option.label}
        </button>
      ))}
    </div>
  );
}

export function EvidenceTag({ kind }: { kind: "measured" | "predicted" | "estimated" }) {
  const tone = { measured: "neutral", predicted: "accent", estimated: "warn" } as const;
  return <Badge tone={tone[kind]}>{kind}</Badge>;
}
