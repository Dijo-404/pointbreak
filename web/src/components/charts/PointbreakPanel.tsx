"use client";

import { useEffect, useState } from "react";
import { cx } from "@/components/ui";
import { Pet } from "@/components/site/Pet";
import { useReducedMotion } from "@/components/site/useReducedMotion";
import type { ChartFit, Pb } from "./fits";

const W = 720;
const H = 360;
const L = 48;
const R = 16;
const T = 16;
const B = 40;
const LO = 8;
const HI = 80;
// Crossing 0.3 on the 0 to 0.6 scale the fit uses, which is 0.5 in the model.
const CROSS = 0.3 / 0.6;
const DRAW_MS = 2600;

const X = (n: number) => L + ((n - LO) / (HI - LO)) * (W - L - R);
const Y = (p: number) => T + (1 - p) * (H - T - B);

function prob(c: number[], n: number, d: number) {
  const z = c[0] + (c[1] * (n - LO)) / (HI - LO) + c[2] * CROSS + c[3] * d;
  return 1 / (1 + Math.exp(-z));
}

function curve(c: number[], d: number) {
  let s = "";
  for (let n = LO; n <= HI; n++) {
    s += `${n === LO ? "M" : "L"}${X(n).toFixed(1)} ${Y(prob(c, n, d)).toFixed(1)}`;
  }
  return s;
}

export function PointbreakPanel({
  fits,
  animate,
  variant = "hero",
}: {
  fits: ChartFit[];
  animate: boolean;
  variant?: "hero" | "full";
}) {
  const reduced = useReducedMotion();
  const [degraded, setDegraded] = useState(true);
  const [t, setT] = useState(0);
  const running = animate && !reduced;

  useEffect(() => {
    if (!running) return;
    let frame = 0;
    const start = performance.now();
    const step = (now: number) => {
      const k = Math.min(1, (now - start) / DRAW_MS);
      setT(1 - (1 - k) ** 3);
      if (k < 1) frame = requestAnimationFrame(step);
    };
    frame = requestAnimationFrame(step);
    return () => cancelAnimationFrame(frame);
  }, [running]);

  const shown = running ? t : 1;
  const d = degraded ? 1 : 0;
  const pbOf = (f: ChartFit): Pb => (degraded ? f.full : f.clean);
  const haiku = fits.find((f) => f.key === "haiku") ?? fits[0];
  const hb = pbOf(haiku).value;
  const n = LO + shown * (HI - LO);
  const reachN = Math.min(n, hb);
  const fallen = n >= hb;
  const label = `Fitted accuracy against pipe count with ${degraded ? "full degradation" : "clean renders"}. ${fits
    .map((f) => `${f.name} reaches 50 percent at ${pbOf(f).value.toFixed(0)} pipes`)
    .join(". ")}.`;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div role="group" aria-label="Image condition" className="inline-flex rounded-lg border border-line bg-card p-0.5 text-sm">
          {[
            { value: true, text: "Full degradation" },
            { value: false, text: "Clean render" },
          ].map((o) => (
            <button
              key={o.text}
              type="button"
              aria-pressed={degraded === o.value}
              onClick={() => setDegraded(o.value)}
              className={cx(
                "rounded-md px-3 py-1.5 transition focus-visible:outline-2 focus-visible:outline-accent",
                degraded === o.value ? "bg-ink text-paper" : "text-mute hover:text-ink",
              )}
            >
              {o.text}
            </button>
          ))}
        </div>
        <ul className="flex gap-4 text-sm">
          {fits.map((f) => (
            <li key={f.key} className="flex items-center gap-2">
              <span className="inline-block h-0.5 w-5" style={{ background: f.color }} aria-hidden="true" />
              {f.name}
            </li>
          ))}
        </ul>
      </div>

      <div className="relative">
        <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={label} className="h-auto w-full">
          {[0, 0.25, 0.5, 0.75, 1].map((p) => (
            <g key={p}>
              <line
                x1={L}
                x2={W - R}
                y1={Y(p)}
                y2={Y(p)}
                className="stroke-line"
                strokeDasharray={p === 0.5 ? "4 5" : undefined}
              />
              <text x={L - 8} y={Y(p) + 4} textAnchor="end" className="fill-mute text-[12px] tabnum">
                {Math.round(p * 100)}%
              </text>
            </g>
          ))}
          {[10, 20, 30, 40, 50, 60, 70, 80].map((v) => (
            <text key={v} x={X(v)} y={H - 14} textAnchor="middle" className="fill-mute text-[12px] tabnum">
              {v}
            </text>
          ))}
          <text x={(L + W - R) / 2} y={H} textAnchor="middle" className="fill-mute text-[12px]">
            pipes in the network
          </text>

          {fits.map((f) => {
            const p = pbOf(f);
            return (
              <rect
                key={`band-${f.key}`}
                x={X(p.lo)}
                y={T}
                width={X(p.hi) - X(p.lo)}
                height={H - T - B}
                fill={f.color}
                fillOpacity={0.12}
              />
            );
          })}

          {fits.map((f) => (
            <path
              key={`curve-${f.key}`}
              d={curve(f.coef, d)}
              fill="none"
              stroke={f.color}
              strokeWidth={3}
              pathLength={1}
              strokeDasharray={1}
              strokeDashoffset={1 - shown}
            />
          ))}

          {fits.map((f) => {
            const p = pbOf(f);
            const at = (p.value - LO) / (HI - LO);
            const above = f.key === "haiku";
            return (
              <g key={`pb-${f.key}`} opacity={shown >= at ? 1 : 0}>
                <circle cx={X(p.value)} cy={Y(0.5)} r={7} fill={f.color} stroke="#fff" strokeWidth={3} />
                <text
                  x={X(p.value)}
                  y={Y(0.5) + (above ? -16 : 26)}
                  textAnchor="middle"
                  className="text-[13px] font-medium tabnum"
                  style={{ fill: f.color }}
                >
                  {f.name} {p.value.toFixed(0)}
                </text>
              </g>
            );
          })}

          {fits.map((f) => (
            <text
              key={`end-${f.key}`}
              x={X(HI) - 6}
              y={Y(prob(f.coef, HI, d)) - 8}
              textAnchor="end"
              className="text-[12px]"
              style={{ fill: f.color }}
            >
              {f.name}
            </text>
          ))}
        </svg>

        {running ? (
          <div
            aria-hidden="true"
            className="pointer-events-none absolute w-9 -translate-x-1/2 -translate-y-full transition-[transform,opacity] duration-700 ease-in"
            style={{
              left: `${(X(reachN) / W) * 100}%`,
              top: `${(Y(prob(haiku.coef, reachN, d)) / H) * 100}%`,
              transform: `translate(-50%, ${fallen ? 160 : 0}px)`,
              opacity: fallen ? 0 : 1,
            }}
          >
            <Pet className="w-full" />
          </div>
        ) : null}
      </div>

      <p className="text-sm text-mute">
        Fitted accuracy with 30% of pipes crossing. Bands are 95% intervals on each pointbreak. The Haiku and Luna
        intervals overlap, and so do the clean and degraded intervals, so neither the model gap nor the degradation
        effect is confirmed.
      </p>

      {variant === "hero" ? (
        <dl className="grid gap-3 sm:grid-cols-2">
          {fits.map((f) => {
            const p = pbOf(f);
            return (
              <div key={f.key} className="rounded-xl border border-line bg-card p-4">
                <dt className="text-sm text-mute">
                  {f.name} pointbreak, {degraded ? "full degradation" : "clean render"}
                </dt>
                <dd className="font-display tabnum mt-1 text-3xl" style={{ color: f.color }}>
                  {p.value.toFixed(0)} pipes
                </dd>
                <dd className="tabnum text-xs text-mute">
                  95% interval {p.lo.toFixed(0)} to {p.hi.toFixed(0)}
                </dd>
              </div>
            );
          })}
        </dl>
      ) : (
        <div className="overflow-x-auto">
          <table className="tabnum w-full min-w-[28rem] text-left text-sm">
            <caption className="sr-only">Pointbreak in pipes with 95% intervals, by model and image condition</caption>
            <thead className="border-b border-line text-mute">
              <tr>
                <th scope="col" className="py-2 font-medium">Model</th>
                <th scope="col" className="py-2 font-medium">Condition</th>
                <th scope="col" className="py-2 font-medium">Pointbreak</th>
                <th scope="col" className="py-2 font-medium">95% interval</th>
              </tr>
            </thead>
            <tbody>
              {fits.flatMap((f) =>
                (
                  [
                    ["Clean render", f.clean],
                    ["Full degradation", f.full],
                  ] as const
                ).map(([cond, p]) => (
                  <tr key={`${f.key}-${cond}`} className="border-b border-line/60">
                    <th scope="row" className="py-2 font-medium" style={{ color: f.color }}>
                      {f.name}
                    </th>
                    <td className="py-2">{cond}</td>
                    <td className="py-2">{p.value.toFixed(1)} pipes</td>
                    <td className="py-2">
                      {p.lo.toFixed(1)} to {p.hi.toFixed(1)}
                    </td>
                  </tr>
                )),
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
