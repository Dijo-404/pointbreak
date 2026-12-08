"use client";

import { useEffect, type RefObject } from "react";
import { prefersReducedMotion } from "@/lib/motion";

type Playable = { pause: () => void; complete: () => void };

// shortcut: page-end fallback checks on scroll only, not on resize, upgrade if layout can reflow without scrolling
export function whenEntered(el: Element, enter: () => void, margin = "0px 0px -10% 0px") {
  let done = false;
  const fire = () => {
    if (done) return;
    done = true;
    io.disconnect();
    window.removeEventListener("scroll", atEnd);
    enter();
  };
  const atEnd = () => {
    const atBottom = window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 4;
    if (atBottom && el.getBoundingClientRect().top < window.innerHeight) fire();
  };
  const io = new IntersectionObserver(([entry]) => entry.isIntersecting && fire(), { threshold: 0, rootMargin: margin });
  io.observe(el);
  window.addEventListener("scroll", atEnd, { passive: true });
  return () => {
    io.disconnect();
    window.removeEventListener("scroll", atEnd);
  };
}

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
    const stop = whenEntered(el, () => {
      runs ??= play(el);
    });
    const finish = () => {
      stop();
      runs ??= play(el);
      runs.forEach((r) => r.complete());
    };
    window.addEventListener("beforeprint", finish);
    return () => {
      stop();
      window.removeEventListener("beforeprint", finish);
      runs?.forEach((r) => r.pause());
    };
  }, [ref, hide, play]);
}
