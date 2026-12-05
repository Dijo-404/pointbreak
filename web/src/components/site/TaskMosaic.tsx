"use client";

import Image from "next/image";
import Link from "next/link";
import { useEffect, useRef } from "react";
import { animate, stagger, utils } from "animejs";
import { DitherTile } from "@/components/site/DitherTile";
import { EvidenceTag, cx } from "@/components/ui";
import { prefersReducedMotion } from "@/lib/motion";
import type { BenchTask, Tier } from "@/lib/types";

export type MosaicTask = Pick<BenchTask, "id" | "tier" | "image" | "pHat" | "params">;

const tierLabel: Record<Tier, string> = { easy: "Easy", frontier: "Frontier", beyond: "Beyond" };
const tierBar: Record<Tier, string> = { easy: "text-good", frontier: "text-warn", beyond: "text-bad" };

export function TaskMosaic({ tasks }: { tasks: MosaicTask[] }) {
  const predicted = (t: MosaicTask) => (t.pHat.haiku + t.pHat.luna) / 2;
  const ordered = [...tasks].sort((a, b) => predicted(b) - predicted(a));
  const grid = useRef<HTMLUListElement>(null);

  useEffect(() => {
    const ul = grid.current;
    if (!ul || prefersReducedMotion() || ul.getBoundingClientRect().top < window.innerHeight * 0.92) return;
    const items = Array.from(ul.children);
    const show = () => items.forEach((t) => t.removeAttribute("data-reveal"));
    items.forEach((t) => t.setAttribute("data-reveal", ""));
    utils.set(items, { scale: 0.94 });
    let anim: ReturnType<typeof animate> | undefined;
    const io = new IntersectionObserver(
      ([entry]) => {
        if (!entry.isIntersecting) return;
        io.disconnect();
        const cols = getComputedStyle(ul).gridTemplateColumns.split(" ").length;
        anim = animate(items, {
          opacity: [0, 1],
          scale: [0.94, 1],
          duration: 600,
          ease: "outExpo",
          delay: stagger(24, { grid: [cols, Math.ceil(items.length / cols)], from: "center" }),
          onComplete: show,
        });
      },
      { threshold: 0.2 },
    );
    io.observe(ul);
    return () => {
      io.disconnect();
      anim?.pause();
      show();
    };
  }, []);

  return (
    <figure className="space-y-5">
      <ul ref={grid} className="grid grid-cols-3 gap-1.5 sm:grid-cols-5 sm:gap-2 md:grid-cols-6 lg:grid-cols-10">
        {ordered.map((t) => {
          return (
            <li key={t.id}>
              <Link
                href={`/benchmark?task=${t.id}`}
                prefetch={false}
                data-cursor={`${tierLabel[t.tier]}, ${t.params.n_pipes} pipes`}
                className="group relative block aspect-square overflow-hidden rounded-lg border border-line bg-card focus-visible:outline-2 focus-visible:outline-ink"
              >
                <DitherTile>
                  <Image
                    src={t.image}
                    alt={`Pipe network task, ${tierLabel[t.tier]} tier, ${t.params.n_pipes} pipes`}
                    width={160}
                    height={160}
                    loading="lazy"
                    sizes="(min-width: 1024px) 10vw, (min-width: 640px) 20vw, 33vw"
                    className="h-full w-full object-cover"
                  />
                </DitherTile>
                <span aria-hidden="true" className={cx("absolute inset-x-0 bottom-0 h-0.5 bg-current", tierBar[t.tier])} />
              </Link>
            </li>
          );
        })}
      </ul>
      <figcaption className="flex flex-col gap-3 text-sm text-mute sm:flex-row sm:items-start sm:justify-between">
        <div className="max-w-xl space-y-2">
          <p>
            These are the real benchmark tasks, ordered from easy to beyond. Predicted accuracy is a prediction from the
            reference models, not a score. Open any tile to see that task on the benchmark page.
          </p>
        </div>
        <div className="shrink-0">
          <EvidenceTag kind="predicted" />
        </div>
      </figcaption>
    </figure>
  );
}
