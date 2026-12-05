import Image from "next/image";
import Link from "next/link";
import { EvidenceTag, Fig, cx } from "@/components/ui";
import type { BenchTask, Tier } from "@/lib/types";

export type MosaicTask = Pick<BenchTask, "id" | "tier" | "image" | "pHat" | "params">;

const tierLabel: Record<Tier, string> = { easy: "Easy", frontier: "Frontier", beyond: "Beyond" };
const tierBar: Record<Tier, string> = { easy: "text-good", frontier: "text-warn", beyond: "text-bad" };

export function TaskMosaic({ tasks }: { tasks: MosaicTask[] }) {
  const predicted = (t: MosaicTask) => (t.pHat.haiku + t.pHat.luna) / 2;
  const ordered = [...tasks].sort((a, b) => predicted(b) - predicted(a));

  return (
    <figure className="space-y-5">
      <ul className="grid grid-cols-3 gap-1.5 sm:grid-cols-5 sm:gap-2 md:grid-cols-6 lg:grid-cols-10">
        {ordered.map((t) => {
          const pct = Math.round(predicted(t) * 100);
          return (
            <li key={t.id}>
              <Link
                href={`/benchmark?task=${t.id}`}
                prefetch={false}
                className="group relative block aspect-square overflow-hidden rounded-sm border border-line bg-card focus-visible:outline-2 focus-visible:outline-accent"
              >
                <Image
                  src={t.image}
                  alt={`Pipe network task, ${tierLabel[t.tier]} tier, ${t.params.n_pipes} pipes`}
                  width={160}
                  height={160}
                  loading="lazy"
                  sizes="(min-width: 1024px) 10vw, (min-width: 640px) 20vw, 33vw"
                  className="h-full w-full object-cover transition duration-300 group-hover:scale-[1.04]"
                />
                <span aria-hidden="true" className={cx("absolute inset-x-0 bottom-0 h-0.5 bg-current", tierBar[t.tier])} />
                <span className="pointer-events-none absolute inset-0 flex flex-col justify-end bg-paper/85 p-2 text-[11px] opacity-0 backdrop-blur-sm transition-opacity group-hover:opacity-100 group-focus-visible:opacity-100">
                  <span className="eyebrow block text-[10px]">{tierLabel[t.tier]}</span>
                  <span className="tabnum block text-ink">{t.params.n_pipes} pipes</span>
                  <span className="tabnum block text-mute">predicted {pct}%</span>
                </span>
              </Link>
            </li>
          );
        })}
      </ul>
      <figcaption className="flex flex-col gap-3 text-sm text-mute sm:flex-row sm:items-start sm:justify-between">
        <div className="max-w-xl space-y-2">
          <Fig n="2.1">Main tasks, easy to beyond</Fig>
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
