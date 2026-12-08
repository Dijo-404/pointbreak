"use client";

import { useRef } from "react";
import { animate, stagger, svg, utils } from "animejs";
import { useEnter } from "./useEnter";

export type PlotRow = {
  label: string;
  value: number;
  lo: number;
  hi: number;
  color: string;
  text: string;
};

const rowsOf = (el: Element) => Array.from(el.querySelectorAll<SVGSVGElement>("[data-row]"));
const whiskersOf = (row: Element) => svg.createDrawable(row.querySelectorAll("[data-whisker]"));

function hidePlot(el: HTMLElement) {
  for (const row of rowsOf(el)) utils.set(whiskersOf(row), { draw: "0 0" });
  const bars = el.querySelectorAll("[data-bar]");
  const bands = el.querySelectorAll("[data-band]");
  const dots = el.querySelectorAll("[data-dot]");
  if (bars.length) utils.set(bars, { scaleX: 0 });
  if (bands.length) utils.set(bands, { scaleX: 0 });
  if (dots.length) utils.set(dots, { scale: 0 });
}

function playPlot(el: HTMLElement) {
  const bars = el.querySelectorAll("[data-bar]");
  const bands = el.querySelectorAll("[data-band]");
  const dots = el.querySelectorAll("[data-dot]");
  return [
    ...rowsOf(el).map((row, i) =>
      animate(whiskersOf(row), { draw: ["0 0", "0 1"], duration: 700, ease: "inOutQuad", delay: i * 70 + 150 }),
    ),
    ...(bands.length ? [animate(bands, { scaleX: [0, 1], duration: 700, ease: "outExpo", delay: stagger(70) })] : []),
    ...(bars.length ? [animate(bars, { scaleX: [0, 1], duration: 700, ease: "outExpo", delay: stagger(70) })] : []),
    ...(dots.length ? [animate(dots, { scale: [0, 1], duration: 500, ease: "outExpo", delay: stagger(70, { start: 250 }) })] : []),
  ];
}

export function IntervalPlot({
  rows,
  min,
  max,
  ticks,
  zero = false,
  bars = false,
  grow = false,
}: {
  rows: PlotRow[];
  min: number;
  max: number;
  ticks: Array<{ value: number; label: string }>;
  zero?: boolean;
  bars?: boolean;
  grow?: boolean;
}) {
  const root = useRef<HTMLDivElement>(null);
  const x = (v: number) => `${((v - min) / (max - min)) * 100}%`;
  useEnter(root, hidePlot, playPlot);

  return (
    <div ref={root} className="space-y-2">
      {rows.map((r) => (
        <div key={r.label} className="grid grid-cols-[8.5rem_1fr] items-center gap-3 sm:grid-cols-[12rem_1fr]">
          <div className="text-sm">
            {r.label}
            <span className="tabnum block text-xs text-mute">{r.text}</span>
          </div>
          <div className="px-3">
            <svg data-row className="block h-7 w-full overflow-visible" role="img" aria-label={`${r.label}: ${r.text}`}>
              {zero ? (
                <line x1={x(0)} x2={x(0)} y1={0} y2={28} strokeDasharray="3 3" style={{ stroke: "var(--mute)" }} />
              ) : null}
              {bars ? (
                <rect
                  data-bar
                  x={0}
                  y={6}
                  width={x(r.value)}
                  height={16}
                  fillOpacity={0.25}
                  style={{ fill: r.color, transformBox: "fill-box", transformOrigin: "left center" }}
                />
              ) : null}
              {grow ? (
                <rect
                  data-band
                  x={x(r.lo)}
                  y={6}
                  width={`${((r.hi - r.lo) / (max - min)) * 100}%`}
                  height={16}
                  fillOpacity={0.2}
                  style={{ fill: r.color, transformBox: "view-box", transformOrigin: `${x(r.value)} 50%` }}
                />
              ) : null}
              <g strokeWidth={2} style={{ stroke: r.color }}>
                <line data-whisker x1={x(r.lo)} x2={x(r.hi)} y1={14} y2={14} />
                <line data-whisker x1={x(r.lo)} x2={x(r.lo)} y1={8} y2={20} />
                <line data-whisker x1={x(r.hi)} x2={x(r.hi)} y1={8} y2={20} />
              </g>
              <circle
                data-dot
                cx={x(r.value)}
                cy={14}
                r={4}
                style={{ fill: r.color, transformBox: "fill-box", transformOrigin: "center" }}
              />
            </svg>
          </div>
        </div>
      ))}
      <div className="grid grid-cols-[8.5rem_1fr] gap-3 sm:grid-cols-[12rem_1fr]">
        <span />
        <div className="tabnum relative mx-3 h-4 text-xs text-mute" aria-hidden="true">
          {ticks.map((t) => (
            <span key={t.value} className="absolute -translate-x-1/2" style={{ left: x(t.value) }}>
              {t.label}
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}

export function IntervalBar({
  lo,
  hi,
  value,
  min,
  max,
  color,
  label,
}: {
  lo: number;
  hi: number;
  value: number | null;
  min: number;
  max: number;
  color: string;
  label: string;
}) {
  const at = (v: number) => `${Math.min(100, Math.max(0, ((v - min) / (max - min)) * 100))}%`;
  return (
    <div role="img" aria-label={label} className="relative h-3 w-32 shrink-0">
      <div className="absolute inset-x-0 inset-y-1 rounded-full bg-surface-3" />
      {min < 0 && max > 0 ? <div className="absolute inset-y-0 w-px bg-mute/50" style={{ left: at(0) }} /> : null}
      <div
        className="absolute inset-y-0.5 rounded-full opacity-60"
        style={{ left: at(lo), width: `calc(${at(hi)} - ${at(lo)})`, background: color }}
      />
      {value === null ? null : (
        <div
          className="absolute top-1/2 h-2.5 w-2.5 -translate-x-1/2 -translate-y-1/2 rounded-full ring-2 ring-card"
          style={{ left: at(value), background: color }}
        />
      )}
    </div>
  );
}
