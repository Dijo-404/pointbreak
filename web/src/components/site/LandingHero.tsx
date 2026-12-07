"use client";

import { useEffect, useRef, useState, type CSSProperties } from "react";
import { animate, onScroll } from "animejs";
import { ButtonLink } from "@/components/ui";
import { Reel } from "@/components/ui/Reel";
import { PointbreakPanel } from "@/components/charts/PointbreakPanel";
import type { ChartFit } from "@/components/charts/fits";
import { useIntroWaiting } from "@/lib/intro";
import { prefersReducedMotion } from "@/lib/motion";

const at = (i: number) => ({ "--i": i }) as CSSProperties;

const localRuns = [
  { name: "Gemma 3 4B", exact: 0, parseFailures: 1 },
  { name: "Qwen3-VL 2B Instruct", exact: 0, parseFailures: 2 },
] as const;

export function LandingHero({ fits, signedIn }: { fits: ChartFit[]; signedIn: boolean }) {
  const waiting = useIntroWaiting();
  const [degraded, setDegraded] = useState(true);
  const copy = useRef<HTMLDivElement>(null);
  const windowRef = useRef<HTMLDivElement>(null);

  const pb = (f: ChartFit) => (degraded ? f.full : f.clean);
  const condition = degraded ? "full degradation" : "clean render";

  useEffect(() => {
    const copyEl = copy.current;
    const winEl = windowRef.current;
    if (!copyEl || !winEl || prefersReducedMotion()) return;
    const drift = animate(copyEl, {
      translateY: [0, -24],
      opacity: [1, 0.6],
      ease: "linear",
      autoplay: onScroll({ target: copyEl, enter: "top top", leave: "top bottom", sync: true }),
    });
    const settle =
      winEl.getBoundingClientRect().top < window.innerHeight
        ? undefined
        : animate(winEl, {
            scale: [0.96, 1],
            translateY: [16, 0],
            ease: "linear",
            autoplay: onScroll({ target: winEl, enter: "bottom top", leave: "55% top", sync: true }),
          });
    return () => {
      drift.revert();
      settle?.revert();
    };
  }, []);

  return (
    <>
      <div>
        <div ref={copy} className="max-w-3xl pt-8 sm:pt-16">
          <h1 className="font-display rise text-4xl leading-[1.08] sm:text-6xl">
            <span className="text-ink">Find the exact point</span> <span className="text-mute">where a vision model stops reading pipes correctly.</span>
          </h1>
          <p className="rise mt-6 max-w-2xl text-lg leading-relaxed text-mute" style={at(1)}>
            Pointbreak draws pipe-network images and asks which fixtures get water. It raises the difficulty until each
            model&apos;s accuracy falls to 50 percent. Every answer is computed from the graph in code, never by a model.
          </p>
          <div className="rise mt-8 flex flex-wrap gap-3" style={at(2)}>
            <ButtonLink href={signedIn ? "/app" : "/signup"} className="h-10">{signedIn ? "Open the app" : "Run your model"}</ButtonLink>
            <ButtonLink href="/benchmark" variant="secondary" className="h-10">
              Browse the benchmark
            </ButtonLink>
          </div>
        </div>

        <figure className="rise mt-14 sm:mt-20" style={at(3)}>
          <div ref={windowRef} className="overflow-hidden rounded-xl border border-line-strong bg-card">
            <div className="flex h-10 items-center justify-between border-b border-line px-4 text-xs text-faint">
              <span>Fitted accuracy by pipe count</span>
              <span>Benchmark v1</span>
            </div>
            <div className="grid lg:grid-cols-[minmax(0,1fr)_18rem]">
              <div className="p-4 sm:p-6">
                <PointbreakPanel
                  fits={fits}
                  animate={!waiting}
                  degraded={degraded}
                  onDegradedChange={setDegraded}
                />
              </div>
              <div className="border-t border-line lg:border-l lg:border-t-0">
                <dl>
                  {fits.map((f) => (
                    <div key={f.key} className="border-b border-line px-5 py-5">
                      <dt className="flex items-center gap-2 text-sm text-mute">
                        <span aria-hidden="true" className="h-2 w-2 rounded-full" style={{ background: f.color }} />
                        {f.name} pointbreak
                      </dt>
                      <dd>
                        <span className="font-display mt-2 block text-4xl">
                          <Reel value={`${pb(f).value.toFixed(1)} pipes`} className="tabnum" />
                        </span>
                        <span className="tabnum mt-1 block text-xs text-faint">
                          {condition}, 95% interval {pb(f).lo.toFixed(1)} to {pb(f).hi.toFixed(1)}
                        </span>
                      </dd>
                    </div>
                  ))}
                </dl>
                <p className="px-5 py-5 text-sm leading-relaxed text-mute">
                  Each model&apos;s clean and degraded intervals overlap, and so do the two models under the same
                  condition. The crossing and degradation coefficients include zero.
                </p>
                <section aria-labelledby="local-runs" className="border-t border-line px-5 py-5">
                  <h3 id="local-runs" className="text-sm text-mute">Local quick runs</h3>
                  <p className="mt-1 text-xs leading-relaxed text-faint">Ollama on CPU. JSON output, 128-token cap.</p>
                  <dl className="mt-3 divide-y divide-line">
                    {localRuns.map((run) => (
                      <div key={run.name} className="py-3 first:pt-0 last:pb-0">
                        <dt className="text-sm font-medium">{run.name}</dt>
                        <dd className="mt-1 flex justify-between gap-3 text-xs text-mute">
                          <span>Exact matches</span>
                          <span className="tabnum text-ink">{run.exact} of 12</span>
                        </dd>
                        <dd className="flex justify-between gap-3 text-xs text-mute">
                          <span>JSON parse failures</span>
                          <span className="tabnum text-ink">{run.parseFailures} of 12</span>
                        </dd>
                      </div>
                    ))}
                  </dl>
                  <p className="mt-3 text-xs leading-relaxed text-faint">
                    One fixed 12-task set per model; no pipe-count sweep to fit a pointbreak.
                  </p>
                </section>
              </div>
            </div>
          </div>
        </figure>
      </div>
    </>
  );
}
