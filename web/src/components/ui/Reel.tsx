"use client";

import { useEffect, useRef, useState } from "react";
import { animate, stagger } from "animejs";
import { prefersReducedMotion } from "@/lib/motion";

function Digit({ d }: { d: number }) {
  const [first] = useState(d);
  return (
    <span className="relative inline-block h-[1em] w-[1ch] overflow-hidden align-bottom leading-none">
      <span
        data-strip
        data-d={d}
        data-cur={first}
        className="flex flex-col will-change-transform"
        style={{ transform: `translateY(${-first * 10}%)` }}
      >
        {[0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((n) => (
          <span key={n} className="block h-[1em] leading-none">
            {n}
          </span>
        ))}
      </span>
    </span>
  );
}

export function Reel({ value, className, gap = 70 }: { value: string; className?: string; gap?: number }) {
  const root = useRef<HTMLSpanElement>(null);
  const shown = useRef(false);

  useEffect(() => {
    const el = root.current;
    if (!el) return;
    const strips = Array.from(el.querySelectorAll<HTMLElement>("[data-strip]"));
    if (!strips.length) return;
    const to = (s: HTMLElement) => Number(s.dataset.d);
    const settle = () => strips.forEach((s) => ((s.style.transform = `translateY(${-to(s) * 10}%)`), (s.dataset.cur = String(to(s)))));
    if (prefersReducedMotion()) return settle();

    const run = () => {
      shown.current = true;
      return animate(strips, {
        translateY: {
          from: (t?: unknown) => `${-Number((t as HTMLElement).dataset.cur) * 10}%`,
          to: (t?: unknown) => `${-to(t as HTMLElement) * 10}%`,
        },
        duration: 1100,
        delay: stagger(gap),
        ease: "outExpo",
        onComplete: () => strips.forEach((s) => (s.dataset.cur = String(to(s)))),
      });
    };

    if (shown.current) {
      const anim = run();
      return () => void anim.pause();
    }
    strips.forEach((s) => ((s.dataset.cur = "0"), (s.style.transform = "translateY(0%)")));
    let anim: ReturnType<typeof run> | undefined;
    const io = new IntersectionObserver(
      ([entry]) => {
        if (!entry.isIntersecting) return;
        io.disconnect();
        anim = run();
      },
      { threshold: 0.6 },
    );
    io.observe(el);
    return () => {
      io.disconnect();
      anim?.pause();
      settle();
    };
  }, [value, gap]);

  return (
    <span ref={root} aria-label={value} className={className}>
      <span aria-hidden="true">
        {[...value].map((c, i) => (/\d/.test(c) ? <Digit key={i} d={Number(c)} /> : <span key={i} className="whitespace-pre">{c}</span>))}
      </span>
    </span>
  );
}
