"use client";

import Image from "next/image";
import { useEffect, useRef } from "react";
import { animate, utils } from "animejs";
import { Card, Notice } from "@/components/ui";
import { prefersReducedMotion } from "@/lib/motion";
import type { BenchTask } from "@/lib/types";
import { useEnter } from "./useEnter";

function Question({ text }: { text: string }) {
  return (
    <p className="text-sm">
      {text.split("`").map((part, i) =>
        i % 2 ? (
          <code key={i} className="rounded bg-surface-2 px-1 font-mono text-xs">
            {part}
          </code>
        ) : (
          part
        ),
      )}
    </p>
  );
}

function Answer({ task }: { task: BenchTask }) {
  return (
    <details className="text-sm">
      <summary className="cursor-pointer text-ink focus-visible:outline-2 focus-visible:outline-ink">
        Show stored answer
      </summary>
      <p className="tabnum mt-2 font-mono text-xs">{task.answer.length ? task.answer.join(", ") : "NONE"}</p>
    </details>
  );
}

export type TwinPair = { reachBase: number; reachTwin: number; answerChange: number };

const pct = (v: number) => `${(v * 100).toFixed(0)}%`;

const hideReach = (el: HTMLElement) => {
  const bar = el.querySelector<HTMLElement>("[data-reach]")!;
  bar.style.width = bar.dataset.from!;
  utils.set(el.querySelector("[data-flip]")!, { opacity: 0 });
};

const playReach = (el: HTMLElement) => {
  const bar = el.querySelector<HTMLElement>("[data-reach]")!;
  return [
    animate(bar, { width: [bar.dataset.from!, bar.dataset.to!], duration: 800, ease: "outExpo" }),
    animate(el.querySelector("[data-flip]")!, { opacity: [0, 1], scale: [0.8, 1], duration: 400, ease: "outBack" }),
  ];
};

function Reach({ base, twin, flip }: { base: number; twin: number; flip: string }) {
  const root = useRef<HTMLDivElement>(null);
  useEnter(root, hideReach, playReach);
  return (
    <div ref={root} className="space-y-2 text-xs text-mute">
      <p>
        Flipping valve <span data-flip className="inline-block rounded bg-ink/10 px-1 font-mono text-ink">{flip}</span> moves
        the reach from {pct(base)} to {pct(twin)}.
      </p>
      <div className="h-1.5 rounded-full bg-surface-3">
        <div className="h-full rounded-full bg-mute" style={{ width: pct(base) }} />
      </div>
      <div className="h-1.5 rounded-full bg-surface-3">
        <div data-reach data-from={pct(base)} data-to={pct(twin)} className="h-full rounded-full bg-ink" style={{ width: pct(twin) }} />
      </div>
    </div>
  );
}

export function TaskDetail({ main, twin, pair }: { main: BenchTask; twin: BenchTask | undefined; pair?: TwinPair }) {
  const root = useRef<HTMLDivElement>(null);
  const first = useRef(true);

  useEffect(() => {
    const el = root.current;
    const initial = first.current;
    first.current = false;
    if (!el || prefersReducedMotion() || (initial && el.getBoundingClientRect().top < window.innerHeight * 0.92)) return;
    const run = animate(el, { opacity: [0, 1], translateY: [8, 0], duration: 400, ease: "outExpo" });
    return () => void run.pause();
  }, [main.id, twin?.id]);

  return (
    <div ref={root} className="grid gap-6 md:grid-cols-2">
      <Card className="space-y-3">
        <h3 className="font-medium">Main task {main.id}</h3>
        <Image
          src={main.image}
          alt={`Main task ${main.id} pipe network, ${main.nFixtures} fixtures`}
          width={1024}
          height={1024}
          className="aspect-square w-full rounded-lg bg-white object-contain"
        />
        <Question text={main.question} />
        <Answer task={main} />
      </Card>
      {twin ? (
        <Card className="space-y-3">
          <h3 className="font-medium">Twin {twin.id}</h3>
          <Image
            src={twin.image}
            alt={`Twin ${twin.id} of ${main.id}, with valve ${twin.flip} flipped`}
            width={1024}
            height={1024}
            loading="lazy"
            className="aspect-square w-full rounded-lg bg-white object-contain"
          />
          <p className="text-sm">
            The twin flips valve <span className="font-mono">{twin.flip}</span>. Everything else is the same.
          </p>
          {pair ? (
            <dl className="tabnum grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
              <dt className="text-mute">Share of fixtures with water, main</dt>
              <dd>{pct(pair.reachBase)}</dd>
              <dt className="text-mute">Share of fixtures with water, twin</dt>
              <dd>{pct(pair.reachTwin)}</dd>
              <dt className="text-mute">Fixtures whose answer changes</dt>
              <dd>{pair.answerChange}</dd>
            </dl>
          ) : null}
          {pair ? <Reach key={`${main.id}-${twin.id}`} base={pair.reachBase} twin={pair.reachTwin} flip={twin.flip ?? ""} /> : null}
          <Answer task={twin} />
        </Card>
      ) : (
        <div className="self-start">
          <Notice>This task has no twin.</Notice>
        </div>
      )}
    </div>
  );
}
