"use client";

import { useEffect, useRef, useState, type CSSProperties } from "react";
import { animate, stagger } from "animejs";
import { prefersReducedMotion } from "@/lib/motion";

const cell = "inline-block h-[1em] leading-none align-bottom";

function Digit({ d }: { d: number }) {
  const [first] = useState(d);
  return (
    <span className={`${cell} relative w-[1ch] overflow-hidden`}>
      <span
        data-strip
        data-d={d}
        data-cur={first}
        className="flex flex-col will-change-transform"
        style={{ transform: `translateY(${-first * 10}%)`, "--d": d } as CSSProperties}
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
    if (el.getBoundingClientRect().top < window.innerHeight) {
      shown.current = true;
      return settle();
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
    <span ref={root} className={className}>
      <span className="sr-only">{value}</span>
      <span aria-hidden="true" className="select-none">
        {[...value].map((c, i) =>
          /\d/.test(c) ? <Digit key={i} d={Number(c)} /> : <span key={i} className={`${cell} whitespace-pre`}>{c}</span>,
        )}
      </span>
    </span>
  );
}
