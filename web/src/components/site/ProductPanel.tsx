"use client";

import { useEffect, useRef } from "react";
import { animate, stagger, utils } from "animejs";
import { cx } from "@/components/ui";
import { IntervalChart } from "@/components/charts/IntervalChart";
import { prefersReducedMotion } from "@/lib/motion";

const tiers = [
  { label: "Easy", value: 0.91, lo: 0.82, hi: 0.97, color: "var(--good)" },
  { label: "Frontier", value: 0.52, lo: 0.38, hi: 0.66, color: "var(--warn)" },
  { label: "Beyond", value: 0.18, lo: 0.08, hi: 0.31, color: "var(--bad)" },
];

const twins = [
  { label: "Both right", n: 9, tone: "bg-good" },
  { label: "Main only", n: 4, tone: "bg-warn" },
  { label: "Twin only", n: 3, tone: "bg-mute" },
  { label: "Both wrong", n: 4, tone: "bg-bad" },
];

const pct = (v: number) => `${Math.round(v * 100)}%`;

export function ProductPanel() {
  const total = twins.reduce((s, t) => s + t.n, 0);
  const root = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = root.current;
    if (!el || prefersReducedMotion() || el.getBoundingClientRect().top < window.innerHeight * 0.92) return;
    const segs = el.querySelectorAll("[data-seg]");
    utils.set(segs, { scaleX: 0 });
    let anim: ReturnType<typeof animate> | undefined;
    const io = new IntersectionObserver(
      ([entry]) => {
        if (!entry.isIntersecting) return;
        io.disconnect();
        anim = animate(segs, { scaleX: [0, 1], duration: 600, delay: stagger(140, { start: 200 }), ease: "outExpo" });
      },
      { threshold: 0.5 },
    );
    io.observe(el);
    return () => {
      io.disconnect();
      anim?.pause();
    };
  }, []);

  return (
    <div ref={root} className="overflow-hidden rounded-xl border border-line-strong bg-card">
      <div className="flex h-10 items-center justify-between border-b border-line px-4 text-xs text-faint">
        <span>Run summary</span>
        <span>Example numbers, not a real run</span>
      </div>
      <div className="space-y-6 p-5 sm:p-6">
        <div className="space-y-1">
          <h3 className="text-sm font-medium">Accuracy by tier</h3>
          <p className="text-sm text-mute">Each bar is a tier. The band is a 95% interval.</p>
        </div>

        <IntervalChart
          rows={tiers.map((t) => ({
            label: t.label,
            value: t.value,
            lo: t.lo,
            hi: t.hi,
            color: t.color,
            text: `${pct(t.value)} (${pct(t.lo)} to ${pct(t.hi)})`,
          }))}
          min={0}
          max={1}
          ticks={[0, 0.25, 0.5, 0.75, 1].map((v) => ({ value: v, label: pct(v) }))}
          bars
        />

        <div className="space-y-3 border-t border-line pt-5">
          <h3 className="text-sm font-medium">Twin consistency, {total} pairs</h3>
          <div
            className="flex h-2 gap-0.5 overflow-hidden rounded-full"
            role="img"
            aria-label="Twin pairs: 9 both right, 4 main only, 3 twin only, 4 both wrong. Example numbers."
          >
            {twins.map((t) => (
              <span key={t.label} data-seg className={cx("h-full origin-left", t.tone)} style={{ width: `${(t.n / total) * 100}%` }} />
            ))}
          </div>
          <dl className="tabnum grid grid-cols-2 gap-x-4 gap-y-1 text-xs text-mute sm:grid-cols-4">
            {twins.map((t) => (
              <div key={t.label} className="flex justify-between gap-2">
                <dt className="flex items-center gap-1.5">
                  <span aria-hidden="true" className={cx("size-2 rounded-full", t.tone)} />
                  {t.label}
                </dt>
                <dd className="text-ink">{t.n}</dd>
              </div>
            ))}
          </dl>
        </div>
      </div>
    </div>
  );
}
