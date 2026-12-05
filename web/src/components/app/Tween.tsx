"use client";

import { useLayoutEffect, useRef } from "react";
import { animate } from "animejs";
import { prefersReducedMotion } from "@/lib/motion";

export function Tween({ value, format, className }: { value: number; format: (v: number) => string; className?: string }) {
  const el = useRef<HTMLSpanElement>(null);
  const shown = useRef<{ v: number } | null>(null);

  useLayoutEffect(() => {
    const node = el.current;
    if (!node) return;
    if (!shown.current || prefersReducedMotion()) {
      shown.current = { v: value };
      node.textContent = format(value);
      return;
    }
    const state = shown.current;
    const anim = animate(state, {
      v: value,
      duration: 700,
      ease: "outExpo",
      onUpdate: () => {
        node.textContent = format(state.v);
      },
    });
    return () => void anim.pause();
  }, [value, format]);

  return <span ref={el} className={className} />;
}
