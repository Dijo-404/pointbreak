"use client";

import Image from "next/image";
import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useEffect, useMemo, useRef, useState, type MouseEvent } from "react";
import { animate, stagger, utils } from "animejs";
import { Badge, Button, Card, Input, Notice, Segmented, cx } from "@/components/ui";
import { prefersReducedMotion } from "@/lib/motion";
import { go } from "@/lib/scroll";
import type { Tier } from "@/lib/types";
import { saveText, toCsv } from "./download";
import { ScrollBox } from "./ScrollBox";
import type { PublicTask } from "./types";

type View = "grid" | "table";
const ENTER = 24;
type TierFilter = "all" | Tier;
type SortKey = "id" | "tier" | "pipes" | "crossing" | "degradation" | "valves" | "fixtures" | "haiku" | "luna";

const TIERS: Array<{ value: TierFilter; label: string }> = [
  { value: "all", label: "All" },
  { value: "easy", label: "Easy" },
  { value: "frontier", label: "Frontier" },
  { value: "beyond", label: "Beyond" },
];
const TIER_RANK: Record<Tier, number> = { easy: 0, frontier: 1, beyond: 2 };
const SORT_KEYS: SortKey[] = ["id", "tier", "pipes", "crossing", "degradation", "valves", "fixtures", "haiku", "luna"];
const COLUMNS: Array<{ key: SortKey; label: string; align?: "right" }> = [
  { key: "id", label: "ID" },
  { key: "tier", label: "Tier" },
  { key: "pipes", label: "Pipes", align: "right" },
  { key: "crossing", label: "Crossing", align: "right" },
  { key: "degradation", label: "Degradation", align: "right" },
  { key: "valves", label: "Valves", align: "right" },
  { key: "fixtures", label: "Fixtures", align: "right" },
  { key: "haiku", label: "Haiku predicted" },
  { key: "luna", label: "Luna predicted" },
];

const numeric: Record<Exclude<SortKey, "id">, (t: PublicTask) => number> = {
  tier: (t) => TIER_RANK[t.tier],
  pipes: (t) => t.pipes,
  crossing: (t) => t.crossing,
  degradation: (t) => t.degradation,
  valves: (t) => t.valves,
  fixtures: (t) => t.fixtures,
  haiku: (t) => t.haiku,
  luna: (t) => t.luna,
};

const pct = (v: number) => `${(v * 100).toFixed(0)}%`;
const label = (tier: Tier) => tier[0].toUpperCase() + tier.slice(1);
const QUESTION: Record<string, string> = { leak: "Leak", pressure: "Pressure" };

function PredictedBar({ value, color, name }: { value: number; color: string; name: string }) {
  return (
    <div className="flex items-center gap-2">
      <div role="img" aria-label={`${name} predicted accuracy ${pct(value)}`} className="h-1.5 w-20 overflow-hidden rounded-full bg-surface-3">
        <div data-fill className="h-full rounded-full" style={{ width: pct(value), background: color, transformOrigin: "0 50%" }} />
      </div>
      <span className="w-9 text-right">{pct(value)}</span>
    </div>
  );
}

function playCards(cards: HTMLElement[], fade: boolean) {
  const fills = cards.flatMap((c) => Array.from(c.querySelectorAll<HTMLElement>("[data-fill]")));
  utils.set(cards, fade ? { opacity: 0, translateY: 12 } : { translateY: 12 });
  utils.set(fills, { scaleX: 0 });
  animate(cards, { ...(fade ? { opacity: 1 } : {}), translateY: 0, duration: 500, ease: "outExpo", delay: stagger(40) });
  animate(fills, { scaleX: 1, duration: 600, ease: "outExpo", delay: stagger(40, { start: 200 }) });
}

export function BenchExplorer({ tasks }: { tasks: PublicTask[] }) {
  const router = useRouter();
  const pathname = usePathname();
  const params = useSearchParams();

  const view: View = params.get("view") === "table" ? "table" : "grid";
  const tier: TierFilter = TIERS.some((t) => t.value === params.get("tier")) ? (params.get("tier") as TierFilter) : "all";
  const sort: SortKey = SORT_KEYS.find((k) => k === params.get("sort")) ?? "id";
  const dir = params.get("dir") === "desc" ? "desc" : "asc";
  const [draft, setDraft] = useState(params.get("q") ?? "");
  const timer = useRef<number | undefined>(undefined);
  const grid = useRef<HTMLUListElement>(null);
  const seen = useRef(new Set<string>());
  const waiting = useRef<HTMLElement[]>([]);
  const entered = useRef(false);
  const io = useRef<IntersectionObserver | null>(null);
  const task = params.get("task");
  const opened = useRef(task);
  const traversed = useRef(false);
  const from = useRef<{ id: string; top: number } | null>(null);

  useEffect(() => {
    if (new URLSearchParams(window.location.search).has("task") && !window.location.hash) {
      document.getElementById("detail")?.scrollIntoView();
    }
    const sync = () => {
      const next = new URLSearchParams(window.location.search);
      window.clearTimeout(timer.current);
      setDraft(next.get("q") ?? "");
      traversed.current = next.get("task") !== opened.current;
    };
    const show = () => {
      io.current?.disconnect();
      entered.current = true;
      utils.set(waiting.current, { opacity: 1, translateY: 0 });
      waiting.current = [];
    };
    window.addEventListener("popstate", sync);
    window.addEventListener("beforeprint", show);
    return () => {
      window.removeEventListener("popstate", sync);
      window.removeEventListener("beforeprint", show);
      io.current?.disconnect();
    };
  }, []);

  useEffect(() => {
    if (task === opened.current) return;
    opened.current = task;
    const back = traversed.current ? from.current : null;
    traversed.current = false;
    if (task) {
      go("detail");
      document.getElementById("detail")?.focus({ preventScroll: true });
      return;
    }
    const frame = requestAnimationFrame(() => {
      const link = back && document.querySelector<HTMLElement>(`[data-id="${back.id}"] a`);
      if (link) {
        window.scrollTo({ top: link.getBoundingClientRect().top + window.scrollY - back.top, behavior: "instant" });
        link.focus({ preventScroll: true });
        return;
      }
      go("explorer");
      document.getElementById("explorer")?.focus({ preventScroll: true });
    });
    return () => cancelAnimationFrame(frame);
  }, [task]);

  const remember = (id: string) => (e: MouseEvent<HTMLAnchorElement>) => {
    from.current = { id, top: e.currentTarget.getBoundingClientRect().top };
  };

  const update = (patch: Record<string, string | null>, mode: "push" | "replace" = "push") => {
    const next = new URLSearchParams(params.toString());
    for (const [k, v] of Object.entries(patch)) {
      if (v === null || v === "") next.delete(k);
      else next.set(k, v);
    }
    const qs = next.toString();
    router[mode](qs ? `${pathname}?${qs}` : pathname, { scroll: false });
  };

  const onSearch = (value: string) => {
    setDraft(value);
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => update({ q: value.trim() || null }, "replace"), 250);
  };

  const clearFilters = () => {
    window.clearTimeout(timer.current);
    setDraft("");
    update({ q: null, tier: null });
    document.getElementById("bench-search")?.focus();
  };

  const onSort = (key: SortKey) => {
    const nextDir = sort === key && dir === "asc" ? "desc" : "asc";
    update({ sort: key === "id" && nextDir === "asc" ? null : key, dir: nextDir === "asc" ? null : nextDir });
  };

  const shown = useMemo(() => {
    const needle = draft.trim().toLowerCase();
    const list = tasks.filter((t) => (tier === "all" || t.tier === tier) && (!needle || t.id.includes(needle)));
    const sign = dir === "asc" ? 1 : -1;
    return list.sort((a, b) => {
      if (sort === "id") return a.id.localeCompare(b.id) * sign;
      return (numeric[sort](a) - numeric[sort](b)) * sign;
    });
  }, [tasks, tier, draft, sort, dir]);

  useEffect(() => {
    const list = grid.current;
    if (!list || prefersReducedMotion()) return;
    const fresh = (Array.from(list.children) as HTMLElement[])
      .slice(0, ENTER)
      .filter((c) => !seen.current.has(c.dataset.id ?? ""));
    if (!fresh.length) return;
    fresh.forEach((c) => seen.current.add(c.dataset.id ?? ""));
    if (entered.current) {
      playCards(fresh, true);
      return;
    }
    if (list.getBoundingClientRect().top >= window.innerHeight * 0.92) {
      utils.set(fresh, { opacity: 0 });
      waiting.current.push(...fresh);
      io.current?.disconnect();
      io.current = new IntersectionObserver(
        ([entry]) => {
          if (!entry.isIntersecting) return;
          io.current?.disconnect();
          entered.current = true;
          playCards(waiting.current, true);
          waiting.current = [];
        },
        { threshold: 0, rootMargin: "0px 0px -10% 0px" },
      );
      io.current.observe(list);
      return;
    }
    entered.current = true;
    playCards(fresh, false);
  }, [shown, view]);

  const detailHref = (id: string) => {
    const next = new URLSearchParams(params.toString());
    next.set("task", id);
    return `${pathname}?${next.toString()}#detail`;
  };

  const exportCsv = () =>
    saveText(
      "pointbreak-benchmark-tasks.csv",
      toCsv([
        ["id", "tier", "question_type", "has_twin", "pipes", "crossing_rate", "degradation", "valves", "fixtures", "overpasses", "predicted_haiku", "predicted_luna"],
        ...shown.map((t) => [t.id, t.tier, t.questionType, t.hasTwin ? "yes" : "no", t.pipes, t.crossing, t.degradation, t.valves, t.fixtures, t.overpasses, t.haiku, t.luna]),
      ]),
      "text/csv",
    );

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="flex flex-wrap items-end gap-3">
          <Segmented
            label="View"
            value={view}
            options={[
              { value: "grid", label: "Grid" },
              { value: "table", label: "Table" },
            ]}
            onChange={(v) => update({ view: v === "table" ? "table" : null })}
          />
          <label className="block w-56">
            <span className="mb-1 block text-xs text-mute">Search by ID</span>
            <Input id="bench-search" type="search" value={draft} onChange={(e) => onSearch(e.target.value)} placeholder="e.g. 0d49" />
          </label>
        </div>
        <Button variant="secondary" onClick={exportCsv} disabled={shown.length === 0}>
          Export CSV ({shown.length})
        </Button>
      </div>

      <div className="flex flex-wrap items-center gap-2" role="group" aria-label="Tier filter">
        {TIERS.map((t) => (
          <button
            key={t.value}
            type="button"
            aria-pressed={tier === t.value}
            onClick={() => update({ tier: t.value === "all" ? null : t.value })}
            className={cx(
              "min-h-10 rounded-md border px-3 py-1 text-sm transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink",
              tier === t.value ? "border-ink bg-ink text-paper" : "border-line bg-card text-mute hover:text-ink",
            )}
          >
            {t.label}
          </button>
        ))}
        <p role="status" className="ml-auto text-sm text-mute">
          Showing {shown.length} of {tasks.length} tasks. Predicted accuracy is an estimate, not a measured score.
        </p>
      </div>

      {shown.length === 0 ? (
        <Notice>
          <p>No tasks match {draft.trim() ? `“${draft.trim()}”` : "these filters"}.</p>
          <div className="mt-3">
            <Button variant="secondary" onClick={clearFilters}>
              Clear filters
            </Button>
          </div>
        </Notice>
      ) : view === "grid" ? (
        <ul ref={grid} className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {shown.map((t) => (
            <li key={t.id} data-id={t.id}>
              <Link href={detailHref(t.id)} scroll={false} onClick={remember(t.id)} data-cursor="Open task" className="group block h-full rounded-xl focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink">
                <Card className="flex h-full flex-col gap-3 p-4 transition-colors group-hover:border-line-strong">
                  <Image
                    src={t.image}
                    alt={`Pipe network ${t.id}, ${t.pipes} pipes, ${t.fixtures} fixtures`}
                    width={1024}
                    height={1024}
                    loading="lazy"
                    className="aspect-square w-full rounded-lg bg-white object-contain"
                  />
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-sm">{t.id}</span>
                    <Badge tone="accent">{label(t.tier)}</Badge>
                    {QUESTION[t.questionType] ? <Badge>{QUESTION[t.questionType]}</Badge> : null}
                    {t.hasTwin ? <Badge>Has twin</Badge> : null}
                  </div>
                  <dl className="tabnum grid grid-cols-2 gap-x-3 gap-y-1 text-xs">
                    <dt className="text-mute">Pipes</dt>
                    <dd>{t.pipes}</dd>
                    <dt className="text-mute">Crossing rate</dt>
                    <dd>{t.crossing.toFixed(2)}</dd>
                    <dt className="text-mute">Degradation</dt>
                    <dd>{t.degradation.toFixed(2)}</dd>
                    <dt className="text-mute">Valves, fixtures</dt>
                    <dd>
                      {t.valves}, {t.fixtures}
                    </dd>
                  </dl>
                  <div className="tabnum mt-auto space-y-2 text-xs">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-haiku">Haiku predicted</span>
                      <PredictedBar value={t.haiku} color="var(--haiku)" name="Haiku" />
                    </div>
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-luna">Luna predicted</span>
                      <PredictedBar value={t.luna} color="var(--luna)" name="Luna" />
                    </div>
                  </div>
                  <span className="text-sm text-ink">Open details</span>
                </Card>
              </Link>
            </li>
          ))}
        </ul>
      ) : (
        <ScrollBox>
          <table className="tabnum w-full min-w-[60rem] text-left text-sm">
            <caption className="sr-only">Benchmark tasks, sortable by column</caption>
            <thead className="bg-surface-2 text-xs font-medium text-mute">
              <tr>
                {COLUMNS.map((c) => (
                  <th
                    key={c.key}
                    scope="col"
                    aria-sort={sort === c.key ? (dir === "asc" ? "ascending" : "descending") : "none"}
                    className={cx("px-3 py-2.5 font-medium", c.align === "right" && "text-right")}
                  >
                    <button
                      type="button"
                      onClick={() => onSort(c.key)}
                      className="inline-flex items-center gap-1 hover:text-ink focus-visible:outline-2 focus-visible:outline-ink"
                    >
                      {c.label}
                      <span aria-hidden="true">{sort === c.key ? (dir === "asc" ? "↑" : "↓") : ""}</span>
                    </button>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {shown.map((t) => (
                <tr key={t.id} data-id={t.id} className="border-t border-line">
                  <td className="px-3 py-2">
                    <Link href={detailHref(t.id)} scroll={false} onClick={remember(t.id)} className="font-mono text-ink underline decoration-line-strong underline-offset-4 hover:decoration-ink">
                      {t.id}
                    </Link>
                    {t.hasTwin ? <span className="ml-2 text-xs text-mute">twin</span> : null}
                  </td>
                  <td className="px-3 py-2">
                    {label(t.tier)}
                    {QUESTION[t.questionType] ? <span className="ml-2 text-xs text-mute">{QUESTION[t.questionType]}</span> : null}
                  </td>
                  <td className="px-3 py-2 text-right">{t.pipes}</td>
                  <td className="px-3 py-2 text-right">{t.crossing.toFixed(2)}</td>
                  <td className="px-3 py-2 text-right">{t.degradation.toFixed(2)}</td>
                  <td className="px-3 py-2 text-right">{t.valves}</td>
                  <td className="px-3 py-2 text-right">{t.fixtures}</td>
                  <td className="px-3 py-2">
                    <PredictedBar value={t.haiku} color="var(--haiku)" name="Haiku" />
                  </td>
                  <td className="px-3 py-2">
                    <PredictedBar value={t.luna} color="var(--luna)" name="Luna" />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </ScrollBox>
      )}
    </div>
  );
}
