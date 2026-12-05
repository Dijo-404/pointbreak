"use client";

import { useState, type CSSProperties } from "react";
import { ButtonLink } from "@/components/ui";
import { PointbreakPanel } from "@/components/charts/PointbreakPanel";
import type { ChartFit } from "@/components/charts/fits";
import { useIntroWaiting } from "@/lib/intro";

const at = (i: number) => ({ "--i": i }) as CSSProperties;

export function LandingHero({ fits, signedIn }: { fits: ChartFit[]; signedIn: boolean }) {
  const waiting = useIntroWaiting();
  const [degraded, setDegraded] = useState(true);

  const pb = (f: ChartFit) => (degraded ? f.full : f.clean);
  const condition = degraded ? "full degradation" : "clean render";

  return (
    <>
      <div>
        <div className="max-w-3xl pt-8 sm:pt-16">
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
          <div className="overflow-hidden rounded-xl border border-line-strong bg-card">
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
              <dl className="border-t border-line lg:border-l lg:border-t-0">
                {fits.map((f) => (
                  <div key={f.key} className="border-b border-line px-5 py-5">
                    <dt className="flex items-center gap-2 text-sm text-mute">
                      <span aria-hidden="true" className="h-2 w-2 rounded-full" style={{ background: f.color }} />
                      {f.name} pointbreak
                    </dt>
                    <dd className="font-display tabnum mt-2 text-4xl">{pb(f).value.toFixed(0)} pipes</dd>
                    <p className="tabnum mt-1 text-xs text-faint">
                      {condition}, 95% interval {pb(f).lo.toFixed(0)} to {pb(f).hi.toFixed(0)}
                    </p>
                  </div>
                ))}
                <p className="px-5 py-5 text-sm leading-relaxed text-mute">
                  The intervals overlap between models and between conditions. The crossing and degradation coefficients
                  include zero.
                </p>
              </dl>
            </div>
          </div>
        </figure>
      </div>
    </>
  );
}
