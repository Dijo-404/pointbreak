"use client";

import { useRef } from "react";
import { animate, stagger, utils } from "animejs";
import { EvidenceTag } from "@/components/ui";
import { IntervalBar } from "./IntervalPlot";
import { ScrollBox } from "./ScrollBox";
import { useEnter } from "./useEnter";
import type { LedgerRow, Unit } from "./types";

const scale: Record<Unit, [number, number] | null> = {
  pipes: [8, 80],
  share: [0, 1],
  points: [-40, 40],
  score: null,
  count: null,
};

const color = (model: string) =>
  model === "Haiku" ? "var(--haiku)" : model === "Luna" ? "var(--luna)" : "var(--mute)";

const ENTER_ROWS = 14;

const firstRows = (el: HTMLElement) => Array.from(el.querySelectorAll<HTMLElement>("tr")).slice(0, ENTER_ROWS);

function hideRows(el: HTMLElement) {
  utils.set(firstRows(el), { opacity: 0 });
}

function playRows(el: HTMLElement) {
  return [animate(firstRows(el), { opacity: [0, 1], duration: 500, ease: "outExpo", delay: stagger(45) })];
}

export function LedgerTable({ rows }: { rows: LedgerRow[] }) {
  const body = useRef<HTMLTableSectionElement>(null);
  useEnter(body, hideRows, playRows);

  return (
    <ScrollBox>
      <table className="tabnum w-full min-w-[44rem] text-left text-sm">
        <caption className="sr-only">
          Headline measurements with model, value, 95% interval, evidence label and source key in results.json
        </caption>
        <thead className="bg-surface-2 text-xs font-medium text-mute">
          <tr>
            <th scope="col" className="px-3 py-2.5 font-medium">Measurement</th>
            <th scope="col" className="px-3 py-2.5 font-medium">Model</th>
            <th scope="col" className="px-3 py-2.5 font-medium">Value</th>
            <th scope="col" className="px-3 py-2.5 font-medium">95% interval</th>
            <th scope="col" className="px-3 py-2.5 font-medium">Evidence</th>
            <th scope="col" className="px-3 py-2.5 font-medium">Source file</th>
          </tr>
        </thead>
        <tbody ref={body}>
          {rows.map((r) => {
            const s = scale[r.unit];
            return (
              <tr key={`${r.source}-${r.model}-${r.measurement}`} className="border-t border-line align-top">
                <th scope="row" className="px-3 py-2.5 font-normal">
                  {r.measurement}
                </th>
                <td className="px-3 py-2.5">
                  <div className="font-medium" style={{ color: color(r.model) }}>
                    {r.model}
                  </div>
                  {r.modelId ? <div className="wrap-break-word font-mono text-[11px] text-mute">{r.modelId}</div> : null}
                </td>
                <td className="px-3 py-2.5 font-medium">{r.valueText}</td>
                <td className="px-3 py-2.5">
                  <div className="flex items-center gap-3">
                    {s && r.lo !== null && r.hi !== null ? (
                      <IntervalBar
                        lo={r.lo}
                        hi={r.hi}
                        value={r.value}
                        min={s[0]}
                        max={s[1]}
                        color={color(r.model)}
                        label={`${r.measurement}, ${r.model}: ${r.interval}`}
                      />
                    ) : null}
                    <span className="text-mute">{r.interval}</span>
                  </div>
                </td>
                <td className="px-3 py-2.5">
                  <EvidenceTag kind={r.evidence} />
                </td>
                <td className="max-w-[16rem] wrap-break-word px-3 py-2.5 font-mono text-[11px] text-mute">{r.source.replace(/([._])/g, "$1​")}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </ScrollBox>
  );
}
