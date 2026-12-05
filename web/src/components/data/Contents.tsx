"use client";

import { useEffect, useState } from "react";
import { cx } from "@/components/ui";
import { onGo } from "@/lib/scroll";

export function Contents({ items, label = "Contents" }: { items: Array<{ id: string; label: string }>; label?: string }) {
  const [active, setActive] = useState(items[0]?.id ?? "");

  useEffect(() => {
    const visible = new Set<string>();
    const observer = new IntersectionObserver(
      (entries) => {
        for (const e of entries) {
          if (e.isIntersecting) visible.add(e.target.id);
          else visible.delete(e.target.id);
        }
        const first = items.find((i) => visible.has(i.id));
        if (first) setActive(first.id);
      },
      { rootMargin: "-15% 0px -70% 0px" },
    );
    for (const i of items) {
      const el = document.getElementById(i.id);
      if (el) observer.observe(el);
    }
    return () => observer.disconnect();
  }, [items]);

  return (
    <nav
      aria-label={label}
      data-lenis-prevent
      className="no-print mb-8 lg:sticky lg:top-6 lg:mb-0 lg:max-h-[calc(100vh-3rem)] lg:overflow-y-auto lg:self-start"
    >
      <p className="eyebrow mb-3">{label}</p>
      <ol className="flex flex-wrap gap-x-4 gap-y-1 text-sm lg:flex-col lg:gap-0">
        {items.map((i) => (
          <li key={i.id}>
            <a
              href={`#${i.id}`}
              onClick={(e) => {
                onGo(i.id)(e);
                if (e.defaultPrevented) setActive(i.id);
              }}
              aria-current={active === i.id ? "location" : undefined}
              className={cx(
                "block py-1 transition-colors lg:border-l-2 lg:pl-3",
                active === i.id ? "text-ink lg:border-ink" : "text-mute hover:text-ink lg:border-transparent",
              )}
            >
              {i.label}
            </a>
          </li>
        ))}
      </ol>
    </nav>
  );
}
