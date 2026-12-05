"use client";

import { useEffect, useRef, type ElementType } from "react";
import { prefersReducedMotion } from "@/lib/motion";
import { scramble } from "@/lib/scramble";

export function ScrambleTitle({
  as: Tag = "h2",
  id,
  className,
  children,
  duration = 640,
}: {
  as?: ElementType;
  id?: string;
  className?: string;
  children: string;
  duration?: number;
}) {
  const ref = useRef<HTMLElement>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el || prefersReducedMotion()) return;
    if (el.getBoundingClientRect().top < window.innerHeight * 0.9) return;
    const io = new IntersectionObserver(
      ([entry]) => {
        if (!entry.isIntersecting) return;
        io.disconnect();
        scramble(el, children, { duration });
      },
      { threshold: 0.8 },
    );
    io.observe(el);
    return () => io.disconnect();
  }, [children, duration]);

  return (
    <Tag ref={ref} id={id} className={className}>
      {children}
    </Tag>
  );
}
