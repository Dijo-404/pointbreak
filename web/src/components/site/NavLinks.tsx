"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useLayoutEffect, useRef, useState, useSyncExternalStore } from "react";

type Item = { href: string; label: string };

function Roll({ text }: { text: string }) {
  return (
    <span aria-hidden="true" className="inline-flex [clip-path:inset(0_-1px)]">
      {[...text].map((c, i) => (
        <span
          key={i}
          className="inline-block transition-transform duration-[420ms] ease-[cubic-bezier(0.16,1,0.3,1)] [text-shadow:0_1.4em_currentColor] group-hover/link:-translate-y-[1.4em] group-focus-visible/link:-translate-y-[1.4em] motion-reduce:transition-none"
          style={{ transitionDelay: `${i * 12}ms` }}
        >
          {c === " " ? " " : c}
        </span>
      ))}
    </span>
  );
}

const matches = (path: string, href: string) => path === href || path.startsWith(`${href}/`);

export function useScrolled(threshold = 8) {
  const [scrolled, setScrolled] = useState(false);
  useEffect(() => {
    let frame = 0;
    const read = () => {
      frame = 0;
      setScrolled(window.scrollY > threshold);
    };
    const queue = () => {
      if (!frame) frame = requestAnimationFrame(read);
    };
    read();
    window.addEventListener("scroll", queue, { passive: true });
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener("scroll", queue);
    };
  }, [threshold]);
  return scrolled;
}

type Box = { left: number; width: number };
let last: Box | null = null;

export function NavLinks({ items }: { items: Item[] }) {
  const path = usePathname();
  const list = useRef<HTMLUListElement>(null);
  const pill = useRef<HTMLLIElement>(null);
  const [hover, setHover] = useState<number | null>(null);
  const [box, setBox] = useState<Box | null>(last);
  const placed = useRef(last != null);
  const active = items.reduce(
    (best, item, i) => (matches(path, item.href) && (best < 0 || item.href.length > items[best].href.length) ? i : best),
    -1,
  );
  const target = hover ?? (active >= 0 ? active : null);

  useLayoutEffect(() => {
    const measure = () => {
      const el = target == null ? null : list.current?.children[target + 1];
      const next = el instanceof HTMLElement ? { left: el.offsetLeft, width: el.offsetWidth } : null;
      const li = pill.current;
      if (next && li && !placed.current) {
        placed.current = true;
        li.style.transition = "none";
        Object.assign(li.style, { transform: `translateX(${next.left}px)`, width: `${next.width}px`, opacity: "1" });
        li.getBoundingClientRect();
        li.style.transition = "";
      }
      if (next) last = next;
      setBox(next);
    };
    measure();
    window.addEventListener("resize", measure);
    void document.fonts?.ready.then(measure);
    return () => window.removeEventListener("resize", measure);
  }, [target, path]);

  return (
    <nav aria-label="Main">
      <ul
        ref={list}
        data-no-lens
        onPointerLeave={() => setHover(null)}
        className="relative flex items-center gap-0.5 rounded-full border border-line bg-surface-2/50 p-1 text-xs md:text-sm"
      >
        <li
          ref={pill}
          aria-hidden="true"
          className="pointer-events-none absolute left-0 top-1 bottom-1 rounded-full bg-ink/10 transition-[transform,width,opacity] duration-[450ms] ease-[cubic-bezier(0.16,1,0.3,1)] motion-reduce:transition-none"
          style={{ transform: `translateX(${box?.left ?? 0}px)`, width: box?.width ?? 0, opacity: box ? 1 : 0 }}
        />
        {items.map((item, i) => (
          <li key={item.href} className="relative">
            <Link
              href={item.href}
              aria-label={item.label}
              aria-current={i === active ? "page" : undefined}
              onPointerEnter={(e) => e.pointerType !== "touch" && setHover(i)}
              onFocus={(e) => e.currentTarget.matches(":focus-visible") && setHover(i)}
              onBlur={() => setHover(null)}
              className={`group/link flex min-h-10 items-center rounded-full px-2.5 transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink md:px-3.5 ${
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

const noop = () => () => {};
const isMac = () => /mac|iphone|ipad/i.test(navigator.platform);

export function PaletteKey() {
  const mac = useSyncExternalStore(noop, isMac, () => false);
  return (
    <button
      type="button"
      onClick={() => window.dispatchEvent(new Event("pb:palette"))}
      aria-label="Open the command menu"
      aria-keyshortcuts="Control+K Meta+K"
      className="group/key inline-flex h-10 min-w-10 items-center justify-center gap-1.5 rounded-full px-2 text-xs text-faint transition-colors hover:text-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink"
    >
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" className="sm:pointer-fine:hidden" aria-hidden="true" focusable="false">
        <circle cx="11" cy="11" r="7" />
        <path d="m20 20-3.5-3.5" />
      </svg>
      <kbd className="hidden h-[22px] min-w-[22px] place-items-center rounded-md border border-line-strong bg-ink/[0.06] px-1 font-sans text-[11px] leading-none sm:pointer-fine:grid shadow-[inset_0_-2px_0_rgba(242,243,245,0.1)] transition-[transform,background-color,color] group-hover/key:bg-ink group-hover/key:text-paper group-focus-visible/key:bg-ink group-focus-visible/key:text-paper group-active/key:translate-y-px">
        {mac ? (
          <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false">
            <path d="M15 6v12a3 3 0 1 0 3-3H6a3 3 0 1 0 3 3V6a3 3 0 1 0-3 3h12a3 3 0 1 0-3-3" />
          </svg>
        ) : (
          "Ctrl"
        )}
      </kbd>
      <kbd className="hidden font-sans text-[11px] sm:pointer-fine:inline">K</kbd>
    </button>
  );
}
