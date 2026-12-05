"use client";

import { useEffect, type RefObject } from "react";
import { prefersReducedMotion } from "@/lib/motion";

type Playable = { pause: () => void };

export function useEnter<T extends Element>(
  ref: RefObject<T | null>,
  hide: (el: T) => void,
  play: (el: T) => Playable[],
) {
  useEffect(() => {
    const el = ref.current;
    if (!el || prefersReducedMotion() || el.getBoundingClientRect().top < window.innerHeight * 0.92) return;
    hide(el);
    let runs: Playable[] = [];
    const io = new IntersectionObserver(
      ([entry]) => {
        if (!entry.isIntersecting) return;
        io.disconnect();
        runs = play(el);
      },
      { threshold: 0.35 },
    );
    io.observe(el);
    return () => {
      io.disconnect();
      runs.forEach((r) => r.pause());
    };
  }, [ref, hide, play]);
}
