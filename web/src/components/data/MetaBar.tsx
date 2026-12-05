import type { ReactNode } from "react";

export function MetaBar({ items }: { items: Array<{ label: string; value: ReactNode; title?: string }> }) {
  return (
    <dl className="tabnum grid grid-cols-2 gap-px overflow-hidden rounded-xl border border-line bg-line text-sm md:grid-cols-4">
      {items.map((i) => (
        <div key={i.label} className="bg-card p-3">
          <dt className="eyebrow">{i.label}</dt>
          <dd className="mt-1 wrap-break-word font-mono text-xs text-ink" title={i.title}>
            {i.value}
          </dd>
        </div>
      ))}
      {Array.from({ length: (4 - (items.length % 4)) % 4 }, (_, k) => (
        <div key={`pad-${k}`} className="hidden bg-card md:block" aria-hidden="true" />
      ))}
    </dl>
  );
}
