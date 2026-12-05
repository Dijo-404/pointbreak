"use client";

import { useEffect, useState } from "react";
import { cx } from "@/components/ui";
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

export function LandingHero({ fits }: { fits: ChartFit[] }) {
  const reduced = useReducedMotion();
  const [phase, setPhase] = useState<Phase>("intro");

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
          "space-y-8 transition-opacity duration-700",
          phase === "intro" ? "opacity-0" : "opacity-100",
        )}
      >
        <div className="max-w-3xl">
          <h1 className="font-display text-4xl leading-tight sm:text-5xl">
            Find the exact point where a model <em>breaks</em>.
          </h1>
          <p className="mt-4 text-lg text-mute">
            Pointbreak draws pipe-network images and asks which fixtures get water. It raises the difficulty dials until
            each model&apos;s accuracy drops to 50 percent. Each answer is computed from the graph in code, never by a
            model.
          </p>
        </div>
        <PointbreakPanel fits={fits} animate={phase === "done"} />
      </div>
    </>
  );
}
