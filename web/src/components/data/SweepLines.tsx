"use client";

import { useRef } from "react";
import { animate, stagger, svg, utils } from "animejs";
import { useEnter } from "./useEnter";

export type SweepSeries = {
  name: string;
  color: string;
  points: Array<{ value: number; acc: number }>;
};

const W = 420;
const H = 240;
const L = 40;
const R = 12;
const T = 12;
const B = 40;
const pct = (v: number) => `${Math.round(v * 100)}%`;

const lines = (el: Element) => svg.createDrawable(el.querySelectorAll("[data-line]"));

function hideSweep(el: SVGSVGElement) {
  utils.set(lines(el), { draw: "0 0" });
  utils.set(el.querySelectorAll("[data-dot]"), { scale: 0 });
}

function playSweep(el: SVGSVGElement) {
  return [
    animate(lines(el), { draw: ["0 0", "0 1"], duration: 900, ease: "inOutQuad", delay: stagger(160) }),
    animate(el.querySelectorAll("[data-dot]"), { scale: [0, 1], duration: 400, ease: "outExpo", delay: stagger(70, { start: 500 }) }),
  ];
}

export function SweepLines({
  series,
  xMin,
  xMax,
  xTicks,
  xLabel,
  label,
}: {
  series: SweepSeries[];
  xMin: number;
  xMax: number;
  xTicks: number[];
  xLabel: string;
  label: string;
}) {
  const root = useRef<SVGSVGElement>(null);
  useEnter(root, hideSweep, playSweep);
  const x = (v: number) => L + ((v - xMin) / (xMax - xMin)) * (W - L - R);
  const y = (v: number) => H - B - Math.min(1, Math.max(0, v)) * (H - B - T);

  return (
    <svg ref={root} viewBox={`0 0 ${W} ${H}`} role="img" aria-label={label} className="h-auto w-full bg-card">
      {[0, 0.5, 1].map((t) => (
        <g key={t}>
          <line x1={L} x2={W - R} y1={y(t)} y2={y(t)} style={{ stroke: "var(--line)" }} />
          <text x={L - 6} y={y(t) + 4} textAnchor="end" className="fill-mute text-[11px] tabnum">
            {pct(t)}
          </text>
        </g>
      ))}
      {xTicks.map((v) => (
        <text key={v} x={x(v)} y={H - B + 16} textAnchor="middle" className="fill-mute text-[11px] tabnum">
          {v}
        </text>
      ))}
      <text x={(L + W - R) / 2} y={H - 4} textAnchor="middle" className="fill-mute text-[11px]">
        {xLabel}
      </text>
      {series.map((s) => (
        <g key={s.name} style={{ stroke: s.color, fill: s.color }}>
          <polyline
            data-line
            points={s.points.map((p) => `${x(p.value)},${y(p.acc)}`).join(" ")}
            fill="none"
            strokeWidth={2}
          />
          {s.points.map((p) => (
            <circle
              key={p.value}
              data-dot
              cx={x(p.value)}
              cy={y(p.acc)}
              r={3.5}
              style={{ transformBox: "fill-box", transformOrigin: "center" }}
            />
          ))}
        </g>
      ))}
    </svg>
  );
}
