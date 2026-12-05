"use client";

import { useEffect, useRef } from "react";
import { createTimeline, spring, stagger, svg, utils } from "animejs";
import { prefersReducedMotion } from "@/lib/motion";

export type IntervalRow = {
  label: string;
  value: number;
  lo: number;
  hi: number;
  color: string;
  text: string;
};

const W = 480;
const PAD = 12;

export function IntervalChart({
  rows,
  min,
  max,
  ticks,
  zero = false,
  bars = false,
}: {
  rows: IntervalRow[];
  min: number;
  max: number;
  ticks: Array<{ value: number; label: string }>;
  zero?: boolean;
  bars?: boolean;
}) {
  const root = useRef<HTMLDivElement>(null);
  const x = (v: number) => PAD + ((v - min) / (max - min)) * (W - 2 * PAD);

  useEffect(() => {
    const el = root.current;
    if (!el || prefersReducedMotion() || el.getBoundingClientRect().top < window.innerHeight * 0.92) return;
    const plots = Array.from(el.querySelectorAll<SVGSVGElement>("[data-plot]")).map((plot) => ({
      bar: plot.querySelector("[data-bar]"),
      whiskers: svg.createDrawable(Array.from(plot.querySelectorAll("[data-whisker]"))),
      dot: plot.querySelector("[data-dot]"),
    }));
    const ticksEl = Array.from(el.querySelectorAll("[data-tick]"));
    utils.set(plots.flatMap((p) => (p.bar ? [p.bar] : [])), { scaleX: 0 });
    utils.set(plots.flatMap((p) => (p.dot ? [p.dot] : [])), { scale: 0 });
    utils.set(ticksEl, { opacity: 0 });
    plots.forEach((p) => utils.set(p.whiskers, { draw: "0 0" }));

    let played: ReturnType<typeof createTimeline> | undefined;
    const io = new IntersectionObserver(
      ([entry]) => {
        if (!entry.isIntersecting) return;
        io.disconnect();
        const tl = createTimeline();
        plots.forEach((p, i) => {
          const at = i * 120;
          if (p.bar) tl.add(p.bar, { scaleX: [0, 1], duration: 800, ease: "outExpo" }, at);
          tl.add(p.whiskers, { draw: ["0 0", "0 1"], duration: 500, ease: "outQuad" }, at + 250);
          if (p.dot) tl.add(p.dot, { scale: [0, 1], duration: 600, ease: spring({ bounce: 0.4, duration: 600 }) }, at + 350);
        });
        tl.add(ticksEl, { opacity: [0, 1], duration: 400, delay: stagger(60) }, 300);
        played = tl;
      },
      { threshold: 0.3 },
    );
    io.observe(el);
    return () => {
      io.disconnect();
      played?.pause();
    };
  }, []);

  return (
    <div ref={root} className="space-y-2">
      {rows.map((r) => (
        <div key={r.label} className="grid grid-cols-[8.5rem_1fr] items-center gap-3 sm:grid-cols-[12rem_1fr]">
          <div className="text-sm">
            {r.label}
            <span className="tabnum block text-xs text-mute">{r.text}</span>
          </div>
          <svg data-plot viewBox={`0 0 ${W} 28`} className="h-7 w-full text-mute" role="img" aria-label={`${r.label}: ${r.text}`}>
            {zero ? <line x1={x(0)} x2={x(0)} y1={0} y2={28} stroke="currentColor" strokeDasharray="3 3" /> : null}
            {bars ? (
              <rect
                data-bar
                x={x(min)}
                y={6}
                width={x(r.value) - x(min)}
                height={16}
                style={{ fill: r.color, transformBox: "fill-box", transformOrigin: "0 50%" }}
                fillOpacity={0.2}
              />
            ) : null}
            <g style={{ stroke: r.color }} strokeWidth={2}>
              <line data-whisker x1={x(r.lo)} x2={x(r.hi)} y1={14} y2={14} />
              <line data-whisker x1={x(r.lo)} x2={x(r.lo)} y1={8} y2={20} />
              <line data-whisker x1={x(r.hi)} x2={x(r.hi)} y1={8} y2={20} />
            </g>
            <circle data-dot cx={x(r.value)} cy={14} r={4} style={{ fill: r.color, transformBox: "fill-box", transformOrigin: "center" }} />
          </svg>
        </div>
      ))}
      <div className="grid grid-cols-[8.5rem_1fr] gap-3 sm:grid-cols-[12rem_1fr]">
        <span />
        <div className="relative h-5 text-xs text-mute" aria-hidden="true">
          {ticks.map((t) => (
            <span
              key={t.value}
              data-tick
              className="tabnum absolute top-0 -translate-x-1/2"
              style={{ left: `${((PAD + ((t.value - min) / (max - min)) * (W - 2 * PAD)) / W) * 100}%` }}
            >
              {t.label}
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}
