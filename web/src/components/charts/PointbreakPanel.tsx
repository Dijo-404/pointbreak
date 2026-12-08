"use client";

import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { animate, createTimeline, spring, svg, utils } from "animejs";
import { cx } from "@/components/ui";
import { useReducedMotion } from "@/components/site/useReducedMotion";
import { canHover, clamp, lerp, prefersReducedMotion } from "@/lib/motion";
import type { ChartFit, Pb } from "./fits";

const L = 48;
const R = 16;
const T = 16;
const B = 40;
const LO = 8;
const HI = 80;
// Crossing 0.3 on the 0 to 0.6 scale the fit uses, which is 0.5 in the model.
const CROSS = 0.3 / 0.6;
const DRAW = 2200;
const STEP = 350;
const MORPH = 700;

function prob(c: number[], n: number, d: number) {
  const z = c[0] + (c[1] * (n - LO)) / (HI - LO) + c[2] * CROSS + c[3] * d;
  return 1 / (1 + Math.exp(-z));
}

function frame(W: number) {
  const H = Math.max(240, Math.round(W / 2));
  const X = (n: number) => L + ((n - LO) / (HI - LO)) * (W - L - R);
  const Y = (p: number) => T + (1 - p) * (H - T - B);
  const curve = (c: number[], d: number) => {
    let s = "";
    for (let n = LO; n <= HI; n++) {
      s += `${n === LO ? "M" : "L"}${X(n).toFixed(1)} ${Y(prob(c, n, d)).toFixed(1)}`;
    }
    return s;
  };
  return { W, H, X, Y, curve };
}

function at(f: ChartFit, m: number): Pb {
  const lo = lerp(f.clean.lo, f.full.lo, m);
  const hi = lerp(f.clean.hi, f.full.hi, m);
  return { value: lerp(f.clean.value, f.full.value, m), lo: Math.min(lo, hi), hi: Math.max(lo, hi) };
}

// Curve height under the left edge of an end label, so the falling line stays below the text.
function endY(g: ReturnType<typeof frame>, f: ChartFit, m: number) {
  const left = HI - (6 + f.name.length * 7) / ((g.W - L - R) / (HI - LO));
  return g.Y(prob(f.coef, left, m)) - 6;
}

const nudge = (f: ChartFit) => (f.key === "haiku" ? 10 : -10);
const knock = { stroke: "var(--card)", strokeWidth: 4, paintOrder: "stroke", strokeLinejoin: "round" } as const;

// Time fraction at which inOutQuad reaches a given progress, to time markers with the head.
function quadTime(p: number) {
  return p < 0.5 ? Math.sqrt(p / 2) : 1 - Math.sqrt((1 - p) / 2);
}

export function PointbreakPanel({
  fits,
  animate: play,
  variant = "hero",
  degraded: degradedProp,
  onDegradedChange,
}: {
  fits: ChartFit[];
  animate: boolean;
  variant?: "hero" | "full";
  degraded?: boolean;
  onDegradedChange?: (value: boolean) => void;
}) {
  const reduced = useReducedMotion();
  const [ownDegraded, setOwnDegraded] = useState(true);
  const degraded = degradedProp ?? ownDegraded;
  const setDegraded = onDegradedChange ?? setOwnDegraded;
  const running = play && !reduced;
  const [start] = useState(() => (degraded ? 1 : 0));
  const haiku = fits.find((f) => f.key === "haiku") ?? fits[0];
  const state = useRef({ m: start });
  const head = useRef({ v: 1 });
  const wrap = useRef<HTMLDivElement>(null);
  const svgRef = useRef<SVGSVGElement>(null);
  const [W, setW] = useState(720);
  const g = frame(W);
  const { H, X, Y, curve } = g;
  const geo = useRef(frame(720));
  const hover = useRef<() => void>(() => {});

  useLayoutEffect(() => {
    const el = wrap.current;
    if (!el) return;
    const fit = () => {
      geo.current = frame(el.clientWidth);
      setW(el.clientWidth);
    };
    fit();
    const observer = new ResizeObserver(fit);
    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  const paint = useCallback(() => {
    const { X, Y, curve } = geo.current;
    const m = state.current.m;
    const v = head.current.v;
    const q = (k: string) => wrap.current?.querySelector<SVGElement>(`[data-k="${k}"]`) ?? undefined;
    for (const f of fits) {
      const p = at(f, m);
      q(`curve-${f.key}`)?.setAttribute("d", curve(f.coef, m));
      const band = q(`band-${f.key}`);
      band?.setAttribute("x", String(X(p.lo)));
      band?.setAttribute("width", String(X(p.hi) - X(p.lo)));
      q(`pb-${f.key}`)?.setAttribute("cx", String(X(p.value)));
      q(`pbt-${f.key}`)?.setAttribute("x", String(X(p.value) + nudge(f)));
      const pbv = q(`pbv-${f.key}`);
      if (pbv) pbv.textContent = p.value.toFixed(1);
      q(`end-${f.key}`)?.setAttribute("y", String(endY(geo.current, f, m)));
    }
    const ride = q("ride");
    if (ride) {
      const reach = Math.min(LO + v * (HI - LO), at(haiku, m).value);
      ride.setAttribute("cx", String(X(reach)));
      ride.setAttribute("cy", String(Y(prob(haiku.coef, reach, m))));
      ride.style.opacity = v > 0 ? "1" : "0";
    }
    hover.current();
  }, [fits, haiku]);

  useLayoutEffect(() => {
    if (!running || prefersReducedMotion()) return;
    const { X, Y } = geo.current;
    const q = (k: string) => wrap.current?.querySelector<SVGElement>(`[data-k="${k}"]`) ?? undefined;
    head.current.v = 0;
    paint();
    const tl = createTimeline({ defaults: { ease: "outExpo" } });
    fits.forEach((f, i) => {
      const path = q(`curve-${f.key}`);
      const band = q(`band-${f.key}`);
      const dot = q(`pb-${f.key}`);
      const label = q(`pbt-${f.key}`);
      if (!path || !band || !dot || !label) return;
      const from = i * STEP;
      const p = at(f, state.current.m);
      const mark = from + DRAW * quadTime((p.value - LO) / (HI - LO));
      const [line] = svg.createDrawable(path);
      tl.add(line, { draw: ["0 0", "0 1"], duration: DRAW, ease: "inOutQuad" }, from);
      band.style.transformOrigin = `${X(p.value)}px ${Y(0.5)}px`;
      utils.set(band, { scaleX: 0 });
      tl.add(band, { scaleX: 1, duration: 900 }, from + DRAW * 0.5);
      utils.set(dot, { r: 0 });
      utils.set(label, { opacity: 0 });
      tl.add(dot, { r: 7, ease: spring({ bounce: 0.4, duration: 600 }) }, mark);
      tl.add(label, { opacity: 1, duration: 400, ease: "outQuad" }, mark + 120);
    });
    tl.add(head.current, { v: 1, duration: DRAW, ease: "inOutQuad", onUpdate: paint }, 0);
    svgRef.current?.removeAttribute("data-draw");
    const h = head.current;
    return () => {
      tl.complete();
      h.v = 1;
      paint();
    };
  }, [running, fits, haiku, paint]);

  useEffect(() => paint(), [W, paint]);

  useEffect(() => {
    const target = degraded ? 1 : 0;
    if (state.current.m === target) return;
    if (!running) {
      state.current.m = target;
      paint();
      return;
    }
    const tween = animate(state.current, { m: target, duration: MORPH, ease: "inOutCubic", onUpdate: paint });
    return () => {
      tween.pause();
    };
  }, [degraded, running, paint]);

  useEffect(() => {
    const box = wrap.current;
    const svgEl = svgRef.current;
    if (!box || !svgEl || !canHover()) return;
    const q = (k: string) => wrap.current?.querySelector<HTMLElement & SVGElement>(`[data-k="${k}"]`) ?? undefined;
    let raf = 0;
    let ev: PointerEvent | null = null;

    const hide = () => {
      for (const k of ["guide", "tag", ...fits.map((f) => `hov-${f.key}`)]) {
        const n = q(k);
        if (n) n.style.opacity = "0";
      }
    };

    const write = () => {
      raf = 0;
      if (!ev) return;
      const { W, H, X, Y } = geo.current;
      const sr = svgEl.getBoundingClientRect();
      const br = box.getBoundingClientRect();
      const sx = ((ev.clientX - sr.left) / sr.width) * W;
      if (sx < L || sx > W - R) {
        hide();
        return;
      }
      const n = Math.round(clamp(LO + ((sx - L) / (W - L - R)) * (HI - LO), LO, HI));
      const m = state.current.m;
      const guide = q("guide");
      if (guide) {
        guide.setAttribute("x1", String(X(n)));
        guide.setAttribute("x2", String(X(n)));
        guide.style.opacity = "1";
      }
      for (const f of fits) {
        const dot = q(`hov-${f.key}`);
        if (dot) {
          dot.setAttribute("cx", String(X(n)));
          dot.setAttribute("cy", String(Y(prob(f.coef, n, m))));
          dot.style.opacity = "1";
        }
        const row = q(`tagrow-${f.key}`);
        if (row) row.textContent = `${f.name} ${Math.round(prob(f.coef, n, m) * 100)}%`;
      }
      const headEl = q("taghead");
      if (headEl) headEl.textContent = `${n} pipes`;
      const tag = q("tag");
      if (!tag) return;
      const px = ev.clientX - br.left;
      const py = ev.clientY - br.top;
      const tw = tag.offsetWidth;
      const th = tag.offsetHeight;
      let x = px + 14;
      if (x + tw > box.clientWidth) x = px - tw - 14;
      const k = sr.height / H;
      const top = sr.top - br.top + T * k;
      const bottom = sr.top - br.top + (H - B) * k - th;
      const below = clamp(py + 14, top, bottom);
      const above = clamp(py - th - 14, top, bottom);
      const marks = fits.flatMap((f) => q(`pbt-${f.key}`)?.getBoundingClientRect() ?? []);
      const clear = (y: number) =>
        !marks.some((r) => x < r.right - br.left && x + tw > r.left - br.left && y < r.bottom - br.top && y + th > r.top - br.top);
      const order = py > (top + bottom + th) / 2 ? [above, below] : [below, above];
      const y = order.find(clear) ?? order[0];
      tag.style.transform = `translate3d(${x}px, ${y}px, 0)`;
      tag.style.opacity = "1";
    };

    const move = (e: PointerEvent) => {
      if (e.pointerType === "touch") return;
      ev = e;
      if (!raf) raf = requestAnimationFrame(write);
    };
    const leave = () => {
      ev = null;
      hide();
    };
    hover.current = () => {
      if (ev) write();
    };
    box.addEventListener("pointermove", move);
    box.addEventListener("pointerleave", leave);
    return () => {
      hover.current = () => {};
      cancelAnimationFrame(raf);
      box.removeEventListener("pointermove", move);
      box.removeEventListener("pointerleave", leave);
    };
  }, [fits]);

  const m0 = start;
  const pbOf = (f: ChartFit): Pb => (degraded ? f.full : f.clean);
  const label = `Fitted accuracy against pipe count with ${degraded ? "full degradation" : "clean renders"}. ${fits
    .map((f) => `${f.name} reaches 50 percent at ${pbOf(f).value.toFixed(1)} pipes`)
    .join(". ")}.`;
  const hb0 = at(haiku, m0).value;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div role="group" aria-label="Image condition" data-no-lens className="inline-flex rounded-lg border border-line bg-card p-0.5 text-sm">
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
                "min-h-10 rounded-md px-3 py-1.5 transition-colors focus-visible:outline-2 focus-visible:outline-ink",
                degraded === o.value ? "bg-surface-3 text-ink" : "text-mute hover:text-ink",
              )}
            >
              {o.text}
            </button>
          ))}
        </div>
        <ul className="flex flex-wrap gap-4 text-sm">
          {fits.map((f) => (
            <li key={f.key} className="flex items-center gap-2">
              <span className="inline-block h-0.5 w-5" style={{ background: f.color }} aria-hidden="true" />
              {f.name}
            </li>
          ))}
        </ul>
      </div>

      <div ref={wrap} className="relative">
        <svg ref={svgRef} data-draw={play ? "" : undefined} viewBox={`0 0 ${W} ${H}`} role="img" aria-label={label} className="h-auto w-full">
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
            <text key={v} x={X(v)} y={H - 22} textAnchor="middle" className="fill-mute text-[12px] tabnum">
              {v}
            </text>
          ))}
          <text x={(L + W - R) / 2} y={H - 4} textAnchor="middle" className="fill-mute text-[12px]">
            pipes in the network
          </text>

          {fits.map((f) => {
            const p = at(f, m0);
            return (
              <rect
                key={`band-${f.key}`}
                data-k={`band-${f.key}`}
                x={X(p.lo)}
                y={T}
                width={X(p.hi) - X(p.lo)}
                height={H - T - B}
                style={{ fill: f.color }}
                fillOpacity={0.12}
              />
            );
          })}

          {fits.map((f) => (
            <path
              key={`curve-${f.key}`}
              data-k={`curve-${f.key}`}
              d={curve(f.coef, m0)}
              fill="none"
              style={{ stroke: f.color }}
              strokeWidth={3}
            />
          ))}

          {fits.map((f) => {
            const p = at(f, m0);
            const above = f.key === "haiku";
            return (
              <g key={`pb-${f.key}`}>
                <circle
                  data-k={`pb-${f.key}`}
                  cx={X(p.value)}
                  cy={Y(0.5)}
                  r={7}
                  style={{ fill: f.color, stroke: "var(--card)" }}
                  strokeWidth={3}
                />
                <text
                  data-k={`pbt-${f.key}`}
                  x={X(p.value) + nudge(f)}
                  y={Y(0.5) + (above ? -12 : 20)}
                  textAnchor={above ? "start" : "end"}
                  className="text-[13px] font-medium tabnum"
                  style={{ ...knock, fill: f.color }}
                >
                  {f.name} <tspan data-k={`pbv-${f.key}`}>{p.value.toFixed(1)}</tspan>
                </text>
              </g>
            );
          })}

          {W >= 640 && fits.map((f) => (
            <text
              key={`end-${f.key}`}
              data-k={`end-${f.key}`}
              x={X(HI) - 6}
              y={endY(g, f, m0)}
              textAnchor="end"
              className="text-[12px]"
              style={{ ...knock, fill: f.color }}
            >
              {f.name}
            </text>
          ))}

          <line
            data-k={"guide"}
            x1={L}
            x2={L}
            y1={T}
            y2={H - B}
            className="stroke-mute"
            strokeWidth={1}
            style={{ opacity: 0 }}
          />
          {fits.map((f) => (
            <circle
              key={`hov-${f.key}`}
              data-k={`hov-${f.key}`}
              cx={X(LO)}
              cy={Y(0)}
              r={4.5}
              style={{ fill: f.color, stroke: "var(--card)", strokeWidth: 2, opacity: 0 }}
            />
          ))}
          <circle
            data-k={"ride"}
            cx={X(hb0)}
            cy={Y(prob(haiku.coef, hb0, m0))}
            r={3.5}
            className="fill-ink"
            style={{ stroke: "var(--card)", strokeWidth: 1.5 }}
          />
        </svg>

        <div
          data-k={"tag"}
          aria-hidden="true"
          className="tabnum pointer-events-none absolute left-0 top-0 z-10 whitespace-nowrap rounded-md bg-ink px-2.5 py-1.5 text-xs font-medium leading-4 text-paper"
          style={{ opacity: 0 }}
        >
          <span data-k={"taghead"} className="block" />
          {fits.map((f) => (
            <span key={f.key} data-k={`tagrow-${f.key}`} className="block" />
          ))}
        </div>
      </div>

      <p className="text-sm text-mute">
        Fitted accuracy with 30% of pipes crossing. Bands are 95% intervals on each pointbreak. Each model&apos;s clean
        and degraded intervals overlap, and the two models overlap under the same condition. Haiku clean and Luna
        degraded do not.
      </p>

      {variant === "full" ? (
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
      ) : null}
    </div>
  );
}
