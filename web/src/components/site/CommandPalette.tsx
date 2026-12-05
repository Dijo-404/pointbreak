"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { animate } from "animejs";
import { prefersReducedMotion } from "@/lib/motion";
import { stopScroll } from "@/lib/scroll";

export type Command = { id: string; group: string; label: string; hint?: string; href?: string; keywords?: string };

export function CommandPalette({ commands }: { commands: Command[] }) {
  const router = useRouter();
  const dialog = useRef<HTMLDialogElement>(null);
  const panel = useRef<HTMLDivElement>(null);
  const input = useRef<HTMLInputElement>(null);
  const list = useRef<HTMLUListElement>(null);
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [index, setIndex] = useState(0);

  const results = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return commands;
    const hay = (c: Command) => `${c.label} ${c.hint ?? ""} ${c.group} ${c.keywords ?? ""}`.toLowerCase();
    return commands
      .filter((c) => hay(c).includes(q))
      .sort((a, b) => Number(b.label.toLowerCase().startsWith(q)) - Number(a.label.toLowerCase().startsWith(q)));
  }, [commands, query]);

  const show = useCallback(() => {
    const el = dialog.current;
    if (!el || el.open) return;
    setQuery("");
    setIndex(0);
    setOpen(true);
    el.showModal();
    stopScroll(true);
    requestAnimationFrame(() => input.current?.focus());
    if (!prefersReducedMotion() && panel.current) {
      animate(panel.current, { opacity: [0, 1], translateY: [-12, 0], scale: [0.985, 1], duration: 280, ease: "outExpo" });
    }
  }, []);

  const hide = useCallback(() => {
    const el = dialog.current;
    if (!el?.open) return;
    const done = () => {
      el.close();
      setOpen(false);
      stopScroll(false);
    };
    if (prefersReducedMotion() || !panel.current) return done();
    animate(panel.current, { opacity: 0, translateY: -8, scale: 0.99, duration: 160, ease: "outQuad", onComplete: done });
  }, []);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        if (dialog.current?.open) hide();
        else show();
      }
    };
    window.addEventListener("keydown", onKey);
    window.addEventListener("pb:palette", show);
    return () => {
      window.removeEventListener("keydown", onKey);
      window.removeEventListener("pb:palette", show);
    };
  }, [show, hide]);

  useEffect(() => {
    list.current?.querySelector(`[data-i="${index}"]`)?.scrollIntoView({ block: "nearest" });
  }, [index]);

  const run = (c?: Command) => {
    if (!c?.href) return;
    hide();
    const href = c.href;
    setTimeout(() => (/^https?:/.test(href) ? window.open(href, "_blank", "noopener") : router.push(href)), 120);
  };

  const onKey = (e: React.KeyboardEvent) => {
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setIndex((i) => Math.min(results.length - 1, i + 1));
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setIndex((i) => Math.max(0, i - 1));
    } else if (e.key === "Enter") {
      e.preventDefault();
      run(results[index]);
    } else if (e.key === "Tab") {
      e.preventDefault();
    }
  };

  return (
    <dialog
      ref={dialog}
      aria-label="Command menu"
      data-lenis-prevent
      onCancel={(e) => {
        e.preventDefault();
        hide();
      }}
      onPointerDown={(e) => e.target === e.currentTarget && hide()}
      className="m-0 h-full max-h-none w-full max-w-none bg-transparent p-0 backdrop:bg-black/55 backdrop:backdrop-blur-sm"
    >
      <div className="mx-auto mt-[14vh] w-[min(36rem,calc(100vw-2rem))]" onPointerDown={(e) => e.stopPropagation()}>
        <div ref={panel} className="overflow-hidden rounded-xl border border-line-strong bg-card shadow-[0_28px_70px_-24px_rgba(0,0,0,0.8)]">
          <label className="flex items-center gap-3 border-b border-line px-4">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" className="shrink-0 text-faint" aria-hidden="true">
              <circle cx="11" cy="11" r="7" />
              <path d="m20 20-3.5-3.5" />
            </svg>
            <span className="sr-only">Search pages, results and tasks</span>
            <input
              ref={input}
              value={query}
              onChange={(e) => {
                setQuery(e.target.value);
                setIndex(0);
              }}
              onKeyDown={onKey}
              placeholder="Search pages, results and tasks"
              role="combobox"
              aria-expanded="true"
              aria-controls="palette-list"
              aria-activedescendant={results[index] ? `cmd-${index}` : undefined}
              autoComplete="off"
              spellCheck={false}
              className="h-12 w-full bg-transparent text-sm text-ink outline-none placeholder:text-faint"
            />
            <kbd className="rounded border border-line-strong px-1.5 py-0.5 font-mono text-[10px] text-faint">Esc</kbd>
          </label>
          <ul ref={list} id="palette-list" role="listbox" aria-label="Commands" className="max-h-[min(24rem,50vh)] overflow-y-auto p-2" data-lenis-prevent>
            {results.length === 0 ? <li className="px-3 py-6 text-center text-sm text-mute">Nothing matches &ldquo;{query}&rdquo;</li> : null}
            {results.map((c, i) => {
              const heading = results[i - 1]?.group !== c.group ? c.group : null;
              return (
                <li key={c.id} role="presentation">
                  {heading ? <p className="px-3 pb-1 pt-3 text-xs text-faint">{heading}</p> : null}
                  <div
                    id={`cmd-${i}`}
                    data-i={i}
                    role="option"
                    aria-selected={i === index}
                    onPointerMove={() => setIndex(i)}
                    onClick={() => run(c)}
                    className={`flex cursor-default items-center justify-between gap-4 rounded-lg px-3 py-2 text-sm ${i === index ? "bg-ink/10 text-ink" : "text-mute"}`}
                  >
                    <span className="truncate">{c.label}</span>
                    {c.hint ? <span className="shrink-0 truncate text-xs text-faint">{c.hint}</span> : null}
                  </div>
                </li>
              );
            })}
          </ul>
          <p role="status" className="border-t border-line px-4 py-2 text-xs text-faint">
            {open ? "Up and down to move, Enter to open" : ""}
          </p>
        </div>
      </div>
    </dialog>
  );
}
