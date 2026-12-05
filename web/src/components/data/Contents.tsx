"use client";

import { useEffect, useState } from "react";
import { cx } from "@/components/ui";
import { onGo } from "@/lib/scroll";

export function Contents({ items, label = "Contents" }: { items: Array<{ id: string; label: string }>; label?: string }) {
  const [active, setActive] = useState(items[0]?.id ?? "");

  useEffect(() => {
    const update = () => {
      const atEnd = window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 2;
      const passed = items.filter((i) => {
        const el = document.getElementById(i.id);
        return el !== null && el.getBoundingClientRect().top < 180;
      });
      const current = atEnd ? items.at(-1) : passed.at(-1);
      setActive(current?.id ?? items[0]?.id ?? "");
    };
    update();
    window.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", update);
    return () => {
      window.removeEventListener("scroll", update);
      window.removeEventListener("resize", update);
    };
  }, [items]);

  return (
    <nav
      aria-label={label}
      className="no-print mb-8 lg:sticky lg:top-[88px] lg:mb-0 lg:max-h-[calc(100vh-7rem)] lg:overflow-y-auto lg:self-start"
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
                "flex min-h-10 items-center py-1 transition-colors focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-ink lg:min-h-0 lg:border-l-2 lg:pl-3",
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
