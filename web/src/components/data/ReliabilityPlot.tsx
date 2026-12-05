"use client";

import { useRef } from "react";
import { animate, stagger, svg, utils } from "animejs";
import { useEnter } from "./useEnter";

export type Bin = { mean_p: number; acc: number; wilson: number[] };

const W = 480;
const H = 320;
const L = 48;
const R = 16;
const T = 16;
const B = 44;
const ticks = [0, 0.2, 0.4, 0.6, 0.8, 1];

const x = (v: number) => L + v * (W - L - R);
const y = (v: number) => T + (1 - v) * (H - T - B);

const lines = (el: Element) => svg.createDrawable(el.querySelectorAll("[data-line], [data-whisker]"));

function hidePlot(el: SVGSVGElement) {
  utils.set(lines(el), { draw: "0 0" });
  utils.set(el.querySelectorAll("[data-dot]"), { scale: 0 });
}

function playPlot(el: SVGSVGElement) {
  return [
    animate(lines(el), { draw: ["0 0", "0 1"], duration: 800, ease: "inOutQuad", delay: stagger(40) }),
    animate(el.querySelectorAll("[data-dot]"), { scale: [0, 1], duration: 500, ease: "outExpo", delay: stagger(60, { start: 400 }) }),
  ];
}

export function ReliabilityPlot({ haiku, luna }: { haiku: Bin[]; luna: Bin[] }) {
  const root = useRef<SVGSVGElement>(null);
  useEnter(root, hidePlot, playPlot);
  const models = [
    { name: "Haiku", color: "var(--haiku)", bins: haiku },
    { name: "Luna", color: "var(--luna)", bins: luna },
  ];

  return (
    <svg
      ref={root}
      viewBox={`0 0 ${W} ${H}`}
      role="img"
      aria-label="Reliability diagram: predicted accuracy against observed accuracy for Haiku and Luna, with 95% Wilson intervals and a dashed line for perfect calibration."
      className="h-auto w-full max-w-2xl rounded-xl border border-line bg-card"
    >
      {ticks.map((t) => (
        <g key={t} className="tabnum">
          <line x1={x(t)} x2={x(t)} y1={T} y2={H - B} style={{ stroke: "var(--line)" }} />
          <line x1={L} x2={W - R} y1={y(t)} y2={y(t)} style={{ stroke: "var(--line)" }} />
          <text x={x(t)} y={H - B + 16} textAnchor="middle" className="fill-mute text-[11px]">
            {t.toFixed(1)}
          </text>
          <text x={L - 8} y={y(t) + 4} textAnchor="end" className="fill-mute text-[11px]">
            {t.toFixed(1)}
          </text>
        </g>
      ))}
      <line x1={x(0)} y1={y(0)} x2={x(1)} y2={y(1)} strokeDasharray="4 4" style={{ stroke: "var(--mute)" }} />
      <text x={(L + W - R) / 2} y={H - 6} textAnchor="middle" className="fill-mute text-[11px]">
        predicted probability
      </text>
      <text x={14} y={(T + H - B) / 2} textAnchor="middle" transform={`rotate(-90 14 ${(T + H - B) / 2})`} className="fill-mute text-[11px]">
        observed accuracy
      </text>
      {models.map((m, k) => (
        <g key={m.name} style={{ stroke: m.color, fill: m.color }}>
          <polyline
            data-line
            fill="none"
            strokeWidth={2}
            points={m.bins.map((b) => `${x(b.mean_p)},${y(b.acc)}`).join(" ")}
          />
          {m.bins.map((b) => (
            <g key={b.mean_p}>
              <line data-whisker strokeWidth={1.5} x1={x(b.mean_p)} x2={x(b.mean_p)} y1={y(b.wilson[0])} y2={y(b.wilson[1])} />
              <line data-whisker strokeWidth={1.5} x1={x(b.mean_p) - 4} x2={x(b.mean_p) + 4} y1={y(b.wilson[0])} y2={y(b.wilson[0])} />
              <line data-whisker strokeWidth={1.5} x1={x(b.mean_p) - 4} x2={x(b.mean_p) + 4} y1={y(b.wilson[1])} y2={y(b.wilson[1])} />
              <circle
                data-dot
                cx={x(b.mean_p)}
                cy={y(b.acc)}
                r={4}
                stroke="none"
                style={{ transformBox: "fill-box", transformOrigin: "center" }}
              />
            </g>
          ))}
          <text x={L + 12} y={T + 14 + k * 16} className="text-[11px]" style={{ stroke: "none" }}>
            {m.name}
          </text>
        </g>
      ))}
    </svg>
  );
}
