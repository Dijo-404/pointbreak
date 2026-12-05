"use client";

import Image from "next/image";
import { useEffect, useRef } from "react";
import { createTimeline, stagger, svg, utils } from "animejs";
import { ScrambleTitle } from "@/components/site/ScrambleTitle";
import type { ChartFit } from "@/components/charts/fits";
import { prefersReducedMotion } from "@/lib/motion";

export type Rung = { id: string; image: string; pipes: number; degradation: number; tier: string };
export type TwinPair = {
  main: { id: string; image: string; pipes: number };
  twin: { id: string; image: string };
  flip: string;
  gained: string[];
  lost: string[];
};
type Tier = { name: string; count: number; rule: string };

const W = 320;
const H = 224;
const L = 30;
const R = 12;
const T = 14;
const B = 28;
const LO = 8;
const HI = 80;
const X = (n: number) => L + ((n - LO) / (HI - LO)) * (W - L - R);
const Y = (p: number) => T + (1 - p) * (H - T - B);

function curve(c: number[]) {
  let d = "";
  for (let n = LO; n <= HI; n++) {
    const z = c[0] + (c[1] * (n - LO)) / (HI - LO) + c[2] * 0.5 + c[3];
    d += `${n === LO ? "M" : "L"}${X(n).toFixed(1)} ${Y(1 / (1 + Math.exp(-z))).toFixed(1)}`;
  }
  return d;
}

function useOnView(ref: React.RefObject<HTMLElement | null>, start: (el: HTMLElement) => (() => void) | void) {
  const run = useRef(start);
  useEffect(() => {
    run.current = start;
  });
  useEffect(() => {
    const el = ref.current;
    if (!el || prefersReducedMotion()) return;
    let stop: (() => void) | void;
    const io = new IntersectionObserver(
      ([e]) => {
        if (!e.isIntersecting) return;
        io.disconnect();
        stop = run.current(el);
      },
      { threshold: 0.45 },
    );
    io.observe(el);
    return () => {
      io.disconnect();
      if (typeof stop === "function") stop();
    };
  }, [ref]);
}

const panel = "relative flex h-[18rem] flex-col justify-between overflow-hidden rounded-xl border border-line bg-card p-4";

function Meter({ label, value, strong }: { label: string; value: number; strong?: boolean }) {
  return (
    <div className="space-y-1">
      <p className={`tabnum text-xs ${strong ? "text-ink" : "text-faint"}`}>{label}</p>
      <span className="block h-1 overflow-hidden rounded-full bg-surface-3">
        <span data-meter className={`block h-full origin-left rounded-full ${strong ? "bg-ink" : "bg-mute"}`} style={{ width: `${Math.max(4, value * 100)}%` }} />
      </span>
    </div>
  );
}

function Ladder({ rungs, range }: { rungs: Rung[]; range: { nPipes: number[]; degradation: number[] } }) {
  const root = useRef<HTMLDivElement>(null);
  useOnView(root, (el) => {
    const items = Array.from(el.querySelectorAll<HTMLElement>("[data-rung]"));
    utils.set(items, { opacity: 0, translateY: 14 });
    const meters = Array.from(el.querySelectorAll<HTMLElement>("[data-meter]"));
    utils.set(meters, { scaleX: 0 });
    const tl = createTimeline({ defaults: { ease: "outExpo" } });
    tl.add(items, { opacity: 1, translateY: 0, duration: 800, delay: stagger(140) }).add(meters, { scaleX: 1, duration: 900, delay: stagger(60) }, "-=500");
    return () => void tl.pause();
  });
  return (
    <div ref={root} className={panel}>
      <ul className="grid grid-cols-3 gap-2">
        {rungs.map((r) => (
          <li key={r.id} data-rung className="space-y-2">
            <Image
              src={r.image}
              alt={`Generated pipe network with ${r.pipes} pipes at degradation ${r.degradation.toFixed(2)}`}
              width={240}
              height={240}
              sizes="120px"
              className="aspect-square w-full rounded-md bg-white object-cover"
            />
            <Meter label={`${r.pipes} pipes`} value={(r.pipes - range.nPipes[0]) / (range.nPipes[1] - range.nPipes[0])} strong />
            <Meter label={`degradation ${r.degradation.toFixed(2)}`} value={(r.degradation - range.degradation[0]) / (range.degradation[1] - range.degradation[0])} />
          </li>
        ))}
      </ul>
      <p className="tabnum text-xs text-faint">
        Dials: {range.nPipes[0]} to {range.nPipes[1]} pipes, crossing rate 0 to 0.6, degradation 0 to 1
      </p>
    </div>
  );
}

function Search({ fit }: { fit: ChartFit }) {
  const root = useRef<HTMLDivElement>(null);
  const pb = fit.full;
  const steps = [
    [LO, HI],
    [30, 70],
    [40, 62],
    [pb.lo, pb.hi],
  ];
  const d = curve(fit.coef);
  useOnView(root, (el) => {
    const path = el.querySelector<SVGPathElement>("[data-curve]");
    const band = el.querySelector<SVGRectElement>("[data-band]");
    const edges = el.querySelectorAll<SVGLineElement>("[data-edge]");
    const mark = el.querySelector<SVGCircleElement>("[data-mark]");
    const label = el.querySelector<SVGTextElement>("[data-label]");
    if (!path || !band || !mark || !label) return;
    const state = { lo: steps[0][0], hi: steps[0][1] };
    const place = () => {
      band.setAttribute("x", String(X(state.lo)));
      band.setAttribute("width", String(X(state.hi) - X(state.lo)));
      edges[0]?.setAttribute("x1", String(X(state.lo)));
      edges[0]?.setAttribute("x2", String(X(state.lo)));
      edges[1]?.setAttribute("x1", String(X(state.hi)));
      edges[1]?.setAttribute("x2", String(X(state.hi)));
    };
    place();
    utils.set([band, ...Array.from(edges)], { opacity: 0 });
    utils.set([mark, label], { opacity: 0 });
    const [drawable] = svg.createDrawable(path);
    const tl = createTimeline({ defaults: { ease: "inOutQuad" } });
    tl.add(drawable, { draw: ["0 0", "0 1"], duration: 900 })
      .add([band, ...Array.from(edges)], { opacity: 1, duration: 300 }, "-=200")
      .add(state, {
        lo: steps.map((s) => s[0]),
        hi: steps.map((s) => s[1]),
        duration: 2200,
        ease: "inOutCubic",
        onUpdate: place,
      })
      .add(mark, { opacity: 1, scale: [0, 1], duration: 500, ease: "outBack" }, "-=300")
      .add(label, { opacity: 1, duration: 400 }, "-=300");
    return () => void tl.pause();
  });
  return (
    <div ref={root} className={panel}>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" className="h-auto w-full" aria-label={`The search narrows to the ${fit.name} pointbreak at ${pb.value.toFixed(0)} pipes, 95 percent interval ${pb.lo.toFixed(0)} to ${pb.hi.toFixed(0)}`}>
        <path d={`M${L} ${T}V${H - B}H${W - R}`} className="stroke-line-strong" fill="none" />
        <line x1={L} x2={W - R} y1={Y(0.5)} y2={Y(0.5)} className="stroke-line-strong" strokeDasharray="3 4" />
        <text x={L - 5} y={Y(0.5) + 3} textAnchor="end" className="fill-faint text-[11px]">
          50%
        </text>
        <text x={L} y={H - 10} className="fill-faint tabnum text-[11px]">
          {LO}
        </text>
        <text x={W - R} y={H - 10} textAnchor="end" className="fill-faint tabnum text-[11px]">
          {HI} pipes
        </text>
        <rect data-band x={X(pb.lo)} y={T} width={X(pb.hi) - X(pb.lo)} height={H - T - B} fill="var(--haiku)" fillOpacity={0.12} />
        <line data-edge x1={X(pb.lo)} x2={X(pb.lo)} y1={T} y2={H - B} stroke="var(--haiku)" strokeOpacity={0.5} />
        <line data-edge x1={X(pb.hi)} x2={X(pb.hi)} y1={T} y2={H - B} stroke="var(--haiku)" strokeOpacity={0.5} />
        <path data-curve d={d} fill="none" stroke="var(--haiku)" strokeWidth={2} />
        <circle data-mark cx={X(pb.value)} cy={Y(0.5)} r={5} fill="var(--haiku)" style={{ transformBox: "fill-box", transformOrigin: "center" }} />
        <text data-label x={X(pb.value)} y={Y(0.5) - 11} textAnchor="middle" className="fill-ink tabnum text-[11px]">
          {pb.value.toFixed(0)}
        </text>
      </svg>
      <p className="tabnum text-xs text-faint">
        {fit.name} pointbreak {pb.value.toFixed(0)} pipes, 95% interval {pb.lo.toFixed(0)} to {pb.hi.toFixed(0)}
      </p>
    </div>
  );
}

function Score({ twin, tiers }: { twin: TwinPair | null; tiers: Tier[] }) {
  const root = useRef<HTMLDivElement>(null);
  useOnView(root, (el) => {
    const imgs = Array.from(el.querySelectorAll<HTMLElement>("[data-twin]"));
    const chip = el.querySelector<HTMLElement>("[data-chip]");
    const segs = Array.from(el.querySelectorAll<HTMLElement>("[data-seg]"));
    utils.set(imgs, { opacity: 0, translateY: 12 });
    utils.set(segs, { scaleX: 0 });
    if (chip) utils.set(chip, { opacity: 0 });
    const tl = createTimeline({ defaults: { ease: "outExpo" } });
    tl.add(imgs, { opacity: 1, translateY: 0, duration: 700, delay: stagger(160) });
    if (chip) tl.add(chip, { opacity: 1, duration: 400 }, "-=200");
    tl.add(segs, { scaleX: 1, duration: 700, delay: stagger(110) }, "-=300");
    return () => void tl.pause();
  });
  const diff = twin
    ? twin.gained.length + twin.lost.length > 3
      ? [`${twin.gained.length + twin.lost.length} fixtures change`]
      : [...twin.gained.map((f) => `${f} now receives water`), ...twin.lost.map((f) => `${f} stops receiving water`)]
    : [];
  return (
    <div ref={root} className={panel}>
      {twin ? (
        <div className="space-y-2">
          <div className="grid grid-cols-2 gap-2">
            {[
              { src: twin.main.image, id: twin.main.id, caption: "Frontier task" },
              { src: twin.twin.image, id: twin.twin.id, caption: `Twin, ${twin.flip} flipped` },
            ].map((t) => (
              <figure key={t.id} data-twin className="space-y-1.5">
                <Image src={t.src} alt={`${t.caption}, task ${t.id}`} width={240} height={240} sizes="150px" className="aspect-[4/3] w-full rounded-md bg-white object-cover" />
                <figcaption className="text-xs text-faint">{t.caption}</figcaption>
              </figure>
            ))}
          </div>
          <p data-chip className="text-xs text-mute">
            {twin ? `Flip ${twin.flip}: ` : ""}{diff.join(", ")}
          </p>
        </div>
      ) : null}
      <div className="space-y-2">
        <div className="flex h-1.5 gap-0.5 overflow-hidden rounded-full">
          {tiers.map((t, i) => (
            <span key={t.name} data-seg className={`h-full flex-1 origin-left ${["bg-good", "bg-warn", "bg-bad"][i]}`} />
          ))}
        </div>
        <dl className="grid grid-cols-3 gap-2 text-xs">
          {tiers.map((t) => (
            <div key={t.name}>
              <dt className="text-ink">
                {t.name} <span className="tabnum text-faint">{t.count}</span>
              </dt>
              <dd className="tabnum text-faint">{t.rule}</dd>
            </div>
          ))}
        </dl>
      </div>
    </div>
  );
}

export function HowItWorksPanels({ rungs, range, fit, twin, tiers }: { rungs: Rung[]; range: { nPipes: number[]; degradation: number[] }; fit: ChartFit; twin: TwinPair | null; tiers: Tier[] }) {
  const steps = [
    {
      title: "Generate",
      text: "A scene sampler builds a pipe network with valves, fixtures and overpasses at the difficulty you dial in. A crossing can look like a joint, so the picture is ambiguous on purpose.",
      art: <Ladder rungs={rungs} range={range} />,
    },
    {
      title: "Search",
      text: "Sobol points and a logistic fit find where each model drops to 50 percent along pipe count, crossing rate and image degradation, then narrow the interval around it.",
      art: <Search fit={fit} />,
    },
    {
      title: "Score",
      text: "Tasks are binned by the reference model's predicted accuracy. Each Frontier task gets a counterfactual twin that flips one valve, so the answer changes.",
      art: <Score twin={twin} tiers={tiers} />,
    },
  ];
  return (
    <section aria-labelledby="how" className="space-y-8">
      <ScrambleTitle id="how" className="font-display max-w-2xl text-3xl sm:text-4xl">
        Generate, search, score.
      </ScrambleTitle>
      <ol className="grid gap-5 md:grid-cols-3">
        {steps.map((s) => (
          <li key={s.title} className="space-y-4">
            {s.art}
            <div className="space-y-1.5">
              <h3 className="text-base font-medium">{s.title}</h3>
              <p className="text-sm leading-relaxed text-mute">{s.text}</p>
            </div>
          </li>
        ))}
      </ol>
    </section>
  );
}
