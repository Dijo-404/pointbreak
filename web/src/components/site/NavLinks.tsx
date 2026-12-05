"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";

type Item = { href: string; label: string };

function Roll({ text }: { text: string }) {
  return (
    <span aria-hidden="true" className="inline-flex [clip-path:inset(0_-1px)]">
      {[...text].map((c, i) => (
        <span
          key={i}
          className="inline-block transition-transform duration-[420ms] ease-[cubic-bezier(0.16,1,0.3,1)] [text-shadow:0_1.4em_currentColor] group-hover/link:-translate-y-[1.4em] group-focus-visible/link:-translate-y-[1.4em]"
          style={{ transitionDelay: `${i * 12}ms` }}
        >
          {c === " " ? " " : c}
        </span>
      ))}
    </span>
  );
}

export function NavLinks({ items }: { items: Item[] }) {
  const path = usePathname();
  const list = useRef<HTMLUListElement>(null);
  const [hover, setHover] = useState<number | null>(null);
  const [box, setBox] = useState<{ left: number; width: number } | null>(null);
  const active = items.findIndex((i) => path === i.href || path.startsWith(`${i.href}/`));
  const target = hover ?? (active >= 0 ? active : null);

  useEffect(() => {
    const el = target == null ? null : list.current?.children[target + 1];
    if (!(el instanceof HTMLElement)) return setBox(null);
    setBox({ left: el.offsetLeft, width: el.offsetWidth });
  }, [target, path]);

  return (
    <nav aria-label="Main">
      <ul
        ref={list}
        onPointerLeave={() => setHover(null)}
        className="relative flex items-center gap-0.5 rounded-full border border-line bg-surface-2/50 p-1 text-sm"
      >
        <li
          aria-hidden="true"
          className="pointer-events-none absolute left-0 top-1 bottom-1 rounded-full bg-ink/10 transition-[transform,width,opacity] duration-[450ms] ease-[cubic-bezier(0.16,1,0.3,1)]"
          style={{ transform: `translateX(${box?.left ?? 0}px)`, width: box?.width ?? 0, opacity: box ? 1 : 0 }}
        />
        {items.map((item, i) => (
          <li key={item.href} className="relative">
            <Link
              href={item.href}
              aria-label={item.label}
              aria-current={i === active ? "page" : undefined}
              onPointerEnter={() => setHover(i)}
              onFocus={() => setHover(i)}
              onBlur={() => setHover(null)}
              className={`group/link block rounded-full px-3.5 py-1.5 transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink ${
                i === active || hover === i ? "text-ink" : "text-mute"
              }`}
            >
              <Roll text={item.label} />
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}

export function PaletteKey() {
  return (
    <button
      type="button"
      onClick={() => window.dispatchEvent(new Event("pb:palette"))}
      aria-label="Open the command menu"
      aria-keyshortcuts="Control+K Meta+K"
      className="group/key inline-flex h-8 items-center gap-1.5 rounded-full px-2 text-xs text-faint transition-colors hover:text-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink"
    >
      <kbd className="grid h-[22px] min-w-[22px] place-items-center rounded-md border border-line-strong bg-ink/[0.06] px-1 font-sans text-[11px] leading-none shadow-[inset_0_-2px_0_rgba(242,243,245,0.1)] transition-[transform,background-color,color] group-hover/key:bg-ink group-hover/key:text-paper group-active/key:translate-y-px">
        <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false">
          <path d="M15 6v12a3 3 0 1 0 3-3H6a3 3 0 1 0 3 3V6a3 3 0 1 0-3 3h12a3 3 0 1 0-3-3" />
        </svg>
      </kbd>
      <kbd className="hidden font-sans text-[11px] sm:inline">K</kbd>
    </button>
  );
}
