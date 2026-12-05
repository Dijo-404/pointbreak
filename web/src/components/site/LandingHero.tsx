"use client";

import { useEffect, useState } from "react";
import { ButtonLink, Eyebrow, Fig, Frame, cx } from "@/components/ui";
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
  facts,
  signedIn,
}: {
  fits: ChartFit[];
  facts: Array<{ label: string; value: string }>;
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
          <p className="font-mono text-sm text-mute">filling the pipes…</p>
        </div>
      ) : null}

      <div
        className={cx(
          "relative isolate overflow-hidden transition-opacity duration-700",
          phase === "intro" ? "opacity-0" : "opacity-100",
        )}
      >
        <div aria-hidden="true" className="grid-bg pointer-events-none absolute inset-0 -z-10" />
        <div aria-hidden="true" className="glow pointer-events-none absolute inset-0 -z-10" />

        <div className="max-w-3xl pt-6 sm:pt-10">
          <Eyebrow>Pointbreak / Benchmark v1</Eyebrow>
          <h1 className="font-display mt-4 text-4xl leading-[1.08] tracking-tight sm:text-6xl">
            <span className="text-ink">Find the exact point</span>{" "}
            <span className="text-mute">where a model </span>
            <em className="text-ink">breaks.</em>
          </h1>
          <p className="mt-5 max-w-2xl text-lg text-mute">
            Pointbreak draws pipe-network images and asks which fixtures get water. It raises the difficulty dials until
            each model&apos;s accuracy drops to 50 percent. Each answer is computed from the graph in code, never by a
            model.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <ButtonLink href={signedIn ? "/app" : "/signup"}>
              {signedIn ? "Open the app" : "Run your model"}
            </ButtonLink>
            <ButtonLink href="/benchmark" variant="secondary">
              Browse the benchmark
            </ButtonLink>
          </div>
        </div>

        <div className="mt-12 grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_18rem]">
          <figure className="space-y-3">
            <Frame className="sm:p-6">
              <PointbreakPanel
                fits={fits}
                animate={phase === "done"}
                degraded={degraded}
                onDegradedChange={setDegraded}
              />
            </Frame>
            <figcaption>
              <Fig n="0.1">Pointbreak curves, fitted accuracy against pipe count</Fig>
            </figcaption>
          </figure>

          <dl className="frame rounded-sm text-sm">
            <div className="flex items-center justify-between px-4 py-3">
              <dt className="eyebrow">Spec sheet</dt>
              <dd className="eyebrow">Real numbers</dd>
            </div>
            {facts.map((f) => (
              <div key={f.label} className="flex items-baseline justify-between gap-4 border-t border-line px-4 py-2.5">
                <dt className="eyebrow shrink-0">{f.label}</dt>
                <dd className="tabnum text-right">{f.value}</dd>
              </div>
            ))}
            {fits.map((f) => (
              <div key={f.key} className="border-t border-line px-4 py-3">
                <div className="flex items-baseline justify-between gap-4">
                  <dt className="eyebrow" style={{ color: f.color }}>
                    {f.name} pointbreak
                  </dt>
                  <dd className="font-display tabnum text-2xl" style={{ color: f.color }}>
                    {pb(f).value.toFixed(0)} pipes
                  </dd>
                </div>
                <p className="tabnum mt-1 text-right text-xs text-mute">
                  {condition}, 95% interval {pb(f).lo.toFixed(0)} to {pb(f).hi.toFixed(0)}
                </p>
              </div>
            ))}
            <p className="border-t border-line px-4 py-3 text-xs text-mute">
              Intervals overlap between models and between conditions. Crossing and degradation coefficients include
              zero.
            </p>
          </dl>
        </div>
      </div>
    </>
  );
}
