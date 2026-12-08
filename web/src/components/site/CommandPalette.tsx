"use client";

import { useRouter } from "next/navigation";
import { Fragment, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { animate } from "animejs";
import { prefersReducedMotion } from "@/lib/motion";
import { go, stopScroll } from "@/lib/scroll";

export type Command = { id: string; group: string; label: string; hint?: string; href?: string; keywords?: string };

const kbd = "rounded border border-line-strong px-1 font-mono text-[10px] leading-4 text-mute";

export function CommandPalette({ commands }: { commands: Command[] }) {
  const router = useRouter();
  const dialog = useRef<HTMLDialogElement>(null);
  const panel = useRef<HTMLDivElement>(null);
  const input = useRef<HTMLInputElement>(null);
  const list = useRef<HTMLUListElement>(null);
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [index, setIndex] = useState(0);
  const closing = useRef(false);

  const results = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return commands;
    const hay = (c: Command) => `${c.label} ${c.hint ?? ""} ${c.group} ${c.keywords ?? ""}`.toLowerCase();
    const groups = [...new Set(commands.map((c) => c.group))];
    const rank = (c: Command) => groups.indexOf(c.group) * 2 + Number(!c.label.toLowerCase().startsWith(q));
    return commands.filter((c) => hay(c).includes(q)).sort((a, b) => rank(a) - rank(b));
  }, [commands, query]);

  const show = useCallback(() => {
    const el = dialog.current;
    if (!el || el.open) return;
    closing.current = false;
    setQuery("");
    setIndex(0);
    setOpen(true);
    el.showModal();
    input.current?.focus();
    stopScroll(true);
    if (!prefersReducedMotion() && panel.current) {
      animate(panel.current, { opacity: [0, 1], translateY: [-12, 0], scale: [0.985, 1], duration: 280, ease: "outExpo" });
    }
  }, []);

  const hide = useCallback((then?: () => void) => {
    const el = dialog.current;
    if (!el?.open || closing.current) return;
    closing.current = true;
    const done = () => {
      closing.current = false;
      el.close();
      setOpen(false);
      stopScroll(false);
      then?.();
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
    if (!open) return;
    const block = (e: Event) => {
      if (!list.current?.contains(e.target as Node)) e.preventDefault();
    };
    window.addEventListener("wheel", block, { passive: false });
    window.addEventListener("touchmove", block, { passive: false });
    return () => {
      window.removeEventListener("wheel", block);
      window.removeEventListener("touchmove", block);
    };
  }, [open]);

  useEffect(() => {
    list.current?.querySelector(`[data-i="${index}"]`)?.scrollIntoView({ block: "nearest" });
  }, [index]);

  const jump = (href: string) => {
    const [path, id] = href.split("#");
    if (!id) return router.push(href);
    if (path === window.location.pathname) return go(id);
    router.push(path);
    const start = performance.now();
    const wait = () => {
      if (window.location.pathname === path && document.getElementById(id)) go(id);
      else if (performance.now() - start < 3000) requestAnimationFrame(wait);
    };
    requestAnimationFrame(wait);
  };

  const run = (c?: Command) => {
    if (!c?.href) return;
    const href = c.href;
    hide(() => (/^https?:/.test(href) ? window.open(href, "_blank", "noopener") : jump(href)));
  };

  const onKey = (e: React.KeyboardEvent) => {
    if (e.nativeEvent.isComposing) return;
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
      className="m-0 h-full max-h-none w-full max-w-none bg-transparent p-0 backdrop:bg-black/60 backdrop:backdrop-blur-sm"
    >
      <div className="mx-auto mt-[14vh] w-[min(36rem,calc(100vw-2rem))]" onPointerDown={(e) => e.stopPropagation()}>
        <div
          ref={panel}
          className="overflow-hidden rounded-xl border border-line-strong bg-card shadow-[0_24px_60px_-24px_rgba(0,0,0,0.8)]"
        >
          <div className="flex items-center gap-3 border-b border-line px-4">
            <label className="flex min-w-0 flex-1 items-center gap-3">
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
            </label>
            <button
              type="button"
              onClick={() => hide()}
              aria-label="Close command menu"
              className={`${kbd} relative shrink-0 after:absolute after:-inset-3 hover:text-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink`}
            >
              <span className="pointer-coarse:hidden">Esc</span>
              <span className="hidden pointer-coarse:inline">Close</span>
            </button>
          </div>
          <ul
            ref={list}
            id="palette-list"
            role="listbox"
            aria-label="Commands"
            data-lenis-prevent
            className="max-h-[min(24rem,50vh)] overflow-y-auto overscroll-contain p-2"
          >
            {results.length === 0 ? (
              <li role="presentation" className="px-3 py-8 text-center text-sm text-mute">
                Nothing matches &ldquo;{query}&rdquo;
              </li>
            ) : null}
            {results.map((c, i) => (
              <Fragment key={c.id}>
                {i === 0 || results[i - 1].group !== c.group ? (
                  <li role="presentation" className="px-3 pb-1 pt-3 text-xs font-medium text-faint">
                    {c.group}
                  </li>
                ) : null}
                <li
                  id={`cmd-${i}`}
                  data-i={i}
                  role="option"
                  aria-selected={i === index}
                  onPointerMove={() => setIndex(i)}
                  onClick={() => run(c)}
                  className={`flex cursor-default items-center justify-between gap-4 rounded-lg px-3 py-2 text-sm transition-colors ${
                    i === index ? "bg-surface-3 text-ink" : "text-mute"
                  }`}
                >
                  <span className="truncate">{c.label}</span>
                  {c.hint ? <span className={`shrink-0 truncate text-xs ${i === index ? "text-mute" : "text-faint"}`}>{c.hint}</span> : null}
                </li>
              </Fragment>
            ))}
          </ul>
          <div className="flex items-center justify-between gap-4 border-t border-line px-4 py-2.5 text-xs text-faint">
            <span className="flex flex-wrap items-center gap-x-4 gap-y-1 pointer-coarse:hidden">
              <span>
                <kbd className={kbd}>Up</kbd> <kbd className={kbd}>Down</kbd> move
              </span>
              <span>
                <kbd className={kbd}>Enter</kbd> open
              </span>
              <span>
                <kbd className={kbd}>Esc</kbd> close
              </span>
            </span>
            <span role="status" aria-live="polite" className="tabnum shrink-0">
              {open ? (results.length === 1 ? "1 result" : `${results.length} results`) : ""}
            </span>
          </div>
        </div>
      </div>
    </dialog>
  );
}
