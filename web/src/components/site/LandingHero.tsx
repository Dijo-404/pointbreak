"use client";

import { useEffect, useState } from "react";
import { ButtonLink, cx } from "@/components/ui";
import { PointbreakPanel } from "@/components/charts/PointbreakPanel";
import type { ChartFit } from "@/components/charts/fits";
import { Pet } from "@/components/site/Pet";
import { useReducedMotion } from "@/components/site/useReducedMotion";

const SEEN_KEY = "pointbreak-intro-seen";
type Phase = "intro" | "fade" | "done";

const keyframes = `
@media (prefers-reduced-motion: no-preference) {
  @keyframes pb-pop { from { transform: translateY(60px) scale(.2); opacity: 0 } to { transform: none; opacity: 1 } }
  @keyframes pb-fill { to { width: 100% } }
  .pb-pop { animation: pb-pop .7s cubic-bezier(.2,1.6,.4,1) both }
  .pb-fill { animation: pb-fill 1.5s .3s ease-out forwards }
}`;

export function LandingHero({
  fits,
  signedIn,
}: {
  fits: ChartFit[];
  signedIn: boolean;
}) {
  const reduced = useReducedMotion();
  const [phase, setPhase] = useState<Phase>("intro");
  const [degraded, setDegraded] = useState(true);

  useEffect(() => {
    let seen = false;
    try {
      seen = sessionStorage.getItem(SEEN_KEY) === "1";
    } catch {
      seen = false;
    }
    if (seen || reduced) {
      const skip = setTimeout(() => setPhase("done"), 0);
      return () => clearTimeout(skip);
    }
    const fade = setTimeout(() => setPhase("fade"), 1900);
    const done = setTimeout(() => {
      setPhase("done");
      try {
        sessionStorage.setItem(SEEN_KEY, "1");
      } catch {
        // Storage can be blocked; the intro then simply shows again.
      }
    }, 2600);
    return () => {
      clearTimeout(fade);
      clearTimeout(done);
    };
  }, [reduced]);

  const pb = (f: ChartFit) => (degraded ? f.full : f.clean);
  const condition = degraded ? "full degradation" : "clean render";

  return (
    <>
      <style>{keyframes}</style>
      {phase !== "done" ? (
        <div
          role="status"
          aria-label="Loading"
          className={cx(
            "fixed inset-0 z-50 grid place-content-center justify-items-center gap-6 bg-paper transition-opacity duration-700",
            phase === "fade" && "pointer-events-none opacity-0",
          )}
        >
          <Pet className="pb-pop w-28" />
          <div className="h-2.5 w-48 overflow-hidden rounded border border-line">
            <div className="pb-fill h-full w-0 bg-haiku" />
          </div>
          <p className="text-sm text-mute">Filling the pipes</p>
        </div>
      ) : null}

      <div className={cx("transition-opacity duration-700", phase === "intro" ? "opacity-0" : "opacity-100")}>
        <div className="max-w-3xl pt-8 sm:pt-16">
          <h1 className="font-display text-4xl leading-[1.08] sm:text-6xl">
            <span className="text-ink">Find the exact point</span> <span className="text-mute">where a vision model stops reading pipes correctly.</span>
          </h1>
          <p className="mt-6 max-w-2xl text-lg leading-relaxed text-mute">
            Pointbreak draws pipe-network images and asks which fixtures get water. It raises the difficulty until each
            model&apos;s accuracy falls to 50 percent. Every answer is computed from the graph in code, never by a model.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <ButtonLink href={signedIn ? "/app" : "/signup"}>{signedIn ? "Open the app" : "Run your model"}</ButtonLink>
            <ButtonLink href="/benchmark" variant="secondary">
              Browse the benchmark
            </ButtonLink>
          </div>
        </div>

        <figure className="mt-14 sm:mt-20">
          <div className="overflow-hidden rounded-xl border border-line-strong bg-card">
            <div className="flex h-10 items-center justify-between border-b border-line px-4 text-xs text-faint">
              <span>Fitted accuracy by pipe count</span>
              <span>Benchmark v1</span>
            </div>
            <div className="grid lg:grid-cols-[minmax(0,1fr)_18rem]">
              <div className="p-4 sm:p-6">
                <PointbreakPanel
                  fits={fits}
                  animate={phase === "done"}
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
