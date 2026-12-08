"use client";

import { useRef } from "react";
import { animate, stagger, utils } from "animejs";
import { ScrollBox } from "./ScrollBox";
import { useEnter } from "./useEnter";

export type Curve = { n_pipes: number[]; p_hat: number[]; lo: number[]; hi: number[] };
export type EnvelopeSeries = { name: string; color: string; dashed?: boolean; curve: Curve };
export type Region = [number, number] | null;
export type RegionRow = { name: string; color: string; automate: Region; review: Region; escalate: Region };

const W = 640;
const H = 320;
const L = 48;
const R = 16;
const T = 16;
const B = 36;
const THRESHOLDS = [
  { p: 0.9, label: "90% policy example" },
  { p: 0.75, label: "75%" },
  { p: 0.5, label: "50% research frontier" },
];

const pct = (v: number) => `${Math.round(v * 100)}%`;

export function EnvelopeCurves({ series, label }: { series: EnvelopeSeries[]; label: string }) {
  const xs = series.flatMap((s) => s.curve.n_pipes);
  const x0 = Math.min(...xs);
  const x1 = Math.max(...xs);
  const x = (v: number) => L + ((v - x0) / (x1 - x0)) * (W - L - R);
  const y = (v: number) => H - B - Math.min(1, Math.max(0, v)) * (H - B - T);
  const ticks = [0, 0.25, 0.5, 0.75, 1];

  return (
    <ScrollBox>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={label} className="h-auto min-w-[30rem] w-full bg-card">
        {ticks.map((t) => (
          <g key={t}>
            <line x1={L} x2={W - R} y1={y(t)} y2={y(t)} style={{ stroke: "var(--line)" }} />
            <text x={L - 8} y={y(t) + 4} textAnchor="end" className="fill-mute text-[11px] tabnum">
              {pct(t)}
            </text>
          </g>
        ))}
        {[x0, 20, 40, 60, x1].map((v) => (
          <text key={v} x={x(v)} y={H - B + 16} textAnchor="middle" className="fill-mute text-[11px] tabnum">
            {v}
          </text>
        ))}
        <text x={(L + W - R) / 2} y={H - 4} textAnchor="middle" className="fill-mute text-[11px]">
          Pipes in the network
        </text>
        {THRESHOLDS.map((t) => (
          <g key={t.p}>
            <line x1={L} x2={W - R} y1={y(t.p)} y2={y(t.p)} strokeDasharray="2 4" style={{ stroke: "var(--line-strong)" }} />
            <text x={W - R} y={y(t.p) - 4} textAnchor="end" className="fill-faint text-[11px]">
              {t.label}
            </text>
          </g>
        ))}
        {series.map((s) => {
          const band = [
            ...s.curve.n_pipes.map((v, i) => `${x(v)},${y(s.curve.hi[i])}`),
            ...s.curve.n_pipes.map((v, i) => `${x(v)},${y(s.curve.lo[i])}`).reverse(),
          ].join(" ");
          const line = s.curve.n_pipes.map((v, i) => `${x(v)},${y(s.curve.p_hat[i])}`).join(" ");
          return (
            <g key={s.name} style={{ stroke: s.color, fill: s.color }}>
              <polygon points={band} stroke="none" fillOpacity={0.12} />
              <polyline
                points={line}
                fill="none"
                strokeWidth={2}
                strokeDasharray={s.dashed ? "6 4" : undefined}
              />
            </g>
          );
        })}
      </svg>
    </ScrollBox>
  );
}

const hideSegs = (el: HTMLElement) => utils.set(el.querySelectorAll("[data-seg]"), { scaleX: 0 });
const playSegs = (el: HTMLElement) => [
  animate(el.querySelectorAll("[data-seg]"), { scaleX: [0, 1], duration: 700, ease: "outExpo", delay: stagger(120) }),
];

export function RegionStrip({ rows, lo, hi }: { rows: RegionRow[]; lo: number; hi: number }) {
  const root = useRef<HTMLDivElement>(null);
  useEnter(root, hideSegs, playSegs);
  const x = (v: number) => `${((v - lo) / (hi - lo)) * 100}%`;
  const seg = (r: Region, cls: string, label: string) =>
    r ? (
      <div
        key={label}
        data-seg
        className={`absolute inset-y-0 origin-left ${cls}`}
        style={{ left: x(r[0]), width: `calc(${x(r[1])} - ${x(r[0])})` }}
        title={`${label}: ${r[0].toFixed(1)} to ${r[1].toFixed(1)} pipes`}
      />
    ) : null;

  return (
    <div ref={root} className="space-y-3">
      {rows.map((row) => (
        <div key={row.name} className="grid grid-cols-[7rem_1fr] items-center gap-3 text-sm">
          <span style={{ color: row.color }}>{row.name}</span>
          <div className="relative h-6 overflow-hidden rounded-md bg-surface-3">
            {seg(row.automate, "bg-ink/60", "Automate")}
            {seg(row.review, "bg-ink/20", "Review")}
            {seg(row.escalate, "bg-bad/25", "Escalate")}
          </div>
        </div>
      ))}
      <div className="grid grid-cols-[7rem_1fr] gap-3 text-xs text-mute">
        <span />
        <div className="flex flex-wrap gap-x-5 gap-y-1">
          <span className="inline-flex items-center gap-2">
            <span className="inline-block h-2 w-4 rounded-sm bg-ink/60" aria-hidden="true" />
            Automate
          </span>
          <span className="inline-flex items-center gap-2">
            <span className="inline-block h-2 w-4 rounded-sm bg-ink/20" aria-hidden="true" />
            Review
          </span>
          <span className="inline-flex items-center gap-2">
            <span className="inline-block h-2 w-4 rounded-sm bg-bad/25" aria-hidden="true" />
            Escalate
          </span>
          <span className="tabnum">
            {lo} to {hi} pipes
          </span>
        </div>
      </div>
    </div>
  );
}
