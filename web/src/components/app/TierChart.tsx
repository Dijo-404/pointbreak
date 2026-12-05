"use client";

import { useLayoutEffect, useRef } from "react";
import { animate, createTimeline, spring, stagger, svg, utils } from "animejs";
import { whenVisible } from "@/components/app/Enter";
import { formatPct } from "@/components/app/format";
import { prefersReducedMotion } from "@/lib/motion";
import type { Tier, TierSummary } from "@/lib/types";

const W = 640;
const H = 300;
const L = 56;
const R = 16;
const T = 16;
const B = 44;
const order: Tier[] = ["easy", "frontier", "beyond"];
const label: Record<Tier, string> = { easy: "Easy", frontier: "Frontier", beyond: "Beyond" };

const columnX = (index: number) => L + ((W - L - R) / 3) * (index + 0.5);
const rowY = (value: number) => T + (1 - value) * (H - T - B);

const GAP = 14;

type Playable = { pause: () => unknown };
type Track = { shown: number; target: number; anim?: Playable };

function labelY(own: number, other: number) {
  const y = rowY(own) + 4;
  const otherY = rowY(other) + 4;
  const clash = Math.abs(y - otherY) < GAP;
  if (!clash) return y;
  const shift = (GAP - Math.abs(y - otherY)) / 2;
  return own >= other ? y - shift : y + shift;
}

export function TierChart({ tiers }: { tiers: TierSummary[] }) {
  const root = useRef<SVGSVGElement>(null);
  const tracks = useRef(new WeakMap<Element, Record<string, Track>>());
  const live = useRef(new Set<Track>());

  useLayoutEffect(() => {
    const svgEl = root.current;
    if (!svgEl || prefersReducedMotion()) return;
    const points = Array.from(svgEl.querySelectorAll<SVGElement>('[data-part="point"]'));
    const whiskers = svg.createDrawable(Array.from(svgEl.querySelectorAll<SVGElement>('[data-part="whisker"]')));
    const ticks = Array.from(svgEl.querySelectorAll<SVGElement>('[data-part="tick"]'));
    utils.set(points, { opacity: 0, translateY: -18 });
    utils.set(ticks, { opacity: 0, translateX: -24 });
    utils.set(whiskers, { draw: "0 0" });
    return whenVisible(svgEl, () =>
      createTimeline({ defaults: { ease: "outExpo" } })
        .add(whiskers, { draw: ["0 0", "0 1"], duration: 700, delay: stagger(80) }, 0)
        .add(points, { opacity: [0, 1], translateY: [-18, 0], duration: 600, ease: spring({ bounce: 0.35, duration: 600 }), delay: stagger(80) }, 200)
        .add(ticks, { opacity: [0, 1], translateX: [-24, 0], duration: 500 }, 500),
    );
  }, []);

  useLayoutEffect(() => {
    const set = live.current;
    return () => set.forEach((track) => track.anim?.pause());
  }, []);

  useLayoutEffect(() => {
    const svgEl = root.current;
    if (!svgEl) return;
    const set = live.current;
    const reduced = prefersReducedMotion();
    svgEl.querySelectorAll<SVGElement>("[data-tw]").forEach((el) => {
      const record = tracks.current.get(el) ?? {};
      tracks.current.set(el, record);
      for (const attr of (el.dataset.tw ?? "").split(" ")) {
        const target = Number(el.getAttribute(attr));
        const track = record[attr];
        if (!track) {
          record[attr] = { shown: target, target };
          continue;
        }
        if (track.target === target) continue;
        track.anim?.pause();
        track.target = target;
        if (reduced) {
          track.shown = target;
          el.setAttribute(attr, String(target));
          continue;
        }
        const state = { v: track.shown };
        el.setAttribute(attr, String(state.v));
        track.anim = animate(state, {
          v: target,
          duration: 650,
          ease: "outExpo",
          onUpdate: () => {
            track.shown = state.v;
            el.setAttribute(attr, String(state.v));
          },
          onComplete: () => set.delete(track),
        });
        set.add(track);
      }
    });
  });

  return (
    <>
      <table className="tabnum w-full text-left text-sm sm:hidden">
        <thead className="border-b border-line">
          <tr>
            <th scope="col" className="eyebrow py-2 pr-3 font-normal">Tier</th>
            <th scope="col" className="eyebrow py-2 pr-3 text-right font-normal">This run</th>
            <th scope="col" className="eyebrow py-2 pr-3 text-right font-normal">Haiku</th>
            <th scope="col" className="eyebrow py-2 text-right font-normal">Luna</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-line">
          {order.map((name) => {
            const item = tiers.find((tier) => tier.tier === name);
            const has = item && item.n > 0;
            return (
              <tr key={name}>
                <th scope="row" className="py-2 pr-3 font-normal">{label[name]}</th>
                <td className="py-2 pr-3 text-right text-yours">
                  {has ? `${formatPct(item.acc.p)} (${item.correct} of ${item.n})` : "—"}
                </td>
                <td className="py-2 pr-3 text-right text-haiku">{has ? formatPct(item.refHaiku) : "—"}</td>
                <td className="py-2 text-right text-luna">{has ? formatPct(item.refLuna) : "—"}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
      <svg ref={root} viewBox={`0 0 ${W} ${H}`} role="img" aria-labelledby="tier-chart-title" className="hidden h-auto w-full sm:block">
        <title id="tier-chart-title">Accuracy by tier with 95% intervals and predicted accuracy ticks</title>
        {[0, 0.25, 0.5, 0.75, 1].map((value) => (
          <g key={value}>
            <line x1={L} x2={W - R} y1={rowY(value)} y2={rowY(value)} style={{ stroke: "var(--line)" }} />
            <text x={L - 8} y={rowY(value) + 4} textAnchor="end" fontSize="12" style={{ fill: "var(--mute)" }}>
              {Math.round(value * 100)}%
            </text>
          </g>
        ))}
        {order.map((name, index) => {
          const item = tiers.find((tier) => tier.tier === name);
          const cx = columnX(index);
          if (!item || item.n === 0) {
            return (
              <text key={name} x={cx} y={rowY(0.5)} textAnchor="middle" fontSize="13" style={{ fill: "var(--mute)" }}>
                No finished tasks
              </text>
            );
          }
          return (
            <g key={name}>
              <line
                data-part="whisker"
                data-tw="y1 y2"
                x1={cx}
                x2={cx}
                y1={rowY(item.acc.hi)}
                y2={rowY(item.acc.lo)}
                strokeWidth={4}
                strokeLinecap="round"
                style={{ stroke: "var(--yours)", opacity: 0.35 }}
              />
              <circle data-part="point" data-tw="cy" cx={cx} cy={rowY(item.acc.p)} r={7} style={{ fill: "var(--yours)" }}>
                <title>{`${label[name]}: ${formatPct(item.acc.p)} (${item.correct} of ${item.n})`}</title>
              </circle>
              <line
                data-part="tick"
                data-tw="y1 y2"
                x1={cx - 36}
                x2={cx + 36}
                y1={rowY(item.refHaiku)}
                y2={rowY(item.refHaiku)}
                strokeWidth={2}
                strokeDasharray="4 3"
                style={{ stroke: "var(--haiku)" }}
              />
              <text data-tw="y" x={cx + 40} y={labelY(item.refHaiku, item.refLuna)} fontSize="11" style={{ fill: "var(--haiku)" }}>
                Haiku {formatPct(item.refHaiku)}
              </text>
              <line
                data-part="tick"
                data-tw="y1 y2"
                x1={cx - 36}
                x2={cx + 36}
                y1={rowY(item.refLuna)}
                y2={rowY(item.refLuna)}
                strokeWidth={2}
                strokeDasharray="4 3"
                style={{ stroke: "var(--luna)" }}
              />
              <text data-tw="y" x={cx + 40} y={labelY(item.refLuna, item.refHaiku)} fontSize="11" style={{ fill: "var(--luna)" }}>
                Luna {formatPct(item.refLuna)}
              </text>
              <text x={cx} y={H - 16} textAnchor="middle" fontSize="13" style={{ fill: "var(--ink)" }}>
                {`${label[name]} (n=${item.n})`}
              </text>
            </g>
          );
        })}
      </svg>
    </>
  );
}
