"use client";

import { useLayoutEffect, useRef, type CSSProperties, type ElementType, type ReactNode } from "react";
import { animate, stagger, utils } from "animejs";
import { prefersReducedMotion } from "@/lib/motion";
import { cx } from "@/components/ui";

type Playable = { pause: () => unknown };

export function whenVisible(el: Element, play: () => Playable): () => void {
  let anim: Playable | undefined;
  let io: IntersectionObserver | undefined;
  if (el.getBoundingClientRect().top < window.innerHeight * 0.92) {
    anim = play();
  } else {
    io = new IntersectionObserver(
      ([entry]) => {
        if (!entry.isIntersecting) return;
        io?.disconnect();
        anim = play();
      },
      { threshold: 0, rootMargin: "0px 0px -10% 0px" },
    );
    io.observe(el);
  }
  return () => {
    io?.disconnect();
    anim?.pause();
  };
}

export function Stagger({
  as: Tag = "div",
  className,
  children,
  limit = 12,
  gap = 40,
  y = 8,
}: {
  as?: ElementType;
  className?: string;
  children: ReactNode;
  limit?: number;
  gap?: number;
  y?: number;
}) {
  const root = useRef<HTMLElement>(null);

  useLayoutEffect(() => {
    const el = root.current;
    if (!el || prefersReducedMotion()) return;
    const items = Array.from(el.children).slice(0, limit) as HTMLElement[];
    if (items.length === 0) return;
    utils.set(items, { opacity: 0, translateY: y });
    return whenVisible(el, () =>
      animate(items, {
        opacity: [0, 1],
        translateY: [y, 0],
        duration: 500,
        delay: stagger(gap),
        ease: "outExpo",
      }),
    );
  }, [limit, gap, y]);

  return (
    <Tag ref={root} className={className}>
      {children}
    </Tag>
  );
}

export function Grow({ className, style, delay = 0 }: { className?: string; style?: CSSProperties; delay?: number }) {
  const el = useRef<HTMLSpanElement>(null);

  useLayoutEffect(() => {
    const node = el.current;
    if (!node || prefersReducedMotion()) return;
    utils.set(node, { scaleX: 0 });
    return whenVisible(node, () => animate(node, { scaleX: 1, duration: 700, delay, ease: "outExpo" }));
  }, [delay]);

  return <span ref={el} className={cx("block origin-left", className)} style={style} />;
}
