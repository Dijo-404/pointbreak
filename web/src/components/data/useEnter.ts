"use client";

import { useEffect, type RefObject } from "react";
import { prefersReducedMotion } from "@/lib/motion";

type Playable = { pause: () => void; complete: () => void };

export function useEnter<T extends Element>(
  ref: RefObject<T | null>,
  hide: (el: T) => void,
  play: (el: T) => Playable[],
) {
  useEffect(() => {
    const el = ref.current;
    if (!el || prefersReducedMotion() || el.getBoundingClientRect().top < window.innerHeight * 0.92) return;
    hide(el);
    let runs: Playable[] | null = null;
    const start = () => {
      io.disconnect();
      runs ??= play(el);
      return runs;
    };
    const finish = () => start().forEach((r) => r.complete());
    const io = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) start();
      },
      { threshold: 0, rootMargin: "0px 0px -10% 0px" },
    );
    io.observe(el);
    window.addEventListener("beforeprint", finish);
    return () => {
      io.disconnect();
      window.removeEventListener("beforeprint", finish);
      runs?.forEach((r) => r.pause());
    };
  }, [ref, hide, play]);
}
