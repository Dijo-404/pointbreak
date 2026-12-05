"use client";

import { useEffect, useRef, type ElementType, type ReactNode } from "react";
import { animate, stagger } from "animejs";
import { prefersReducedMotion } from "@/lib/motion";

export function Reveal({
  as: Tag = "div",
  className,
  children,
  y = 16,
  delay = 0,
  each = false,
}: {
  as?: ElementType;
  className?: string;
  children: ReactNode;
  y?: number;
  delay?: number;
  each?: boolean;
}) {
  const root = useRef<HTMLElement>(null);

  useEffect(() => {
    const el = root.current;
    if (!el || prefersReducedMotion()) return;
    if (el.getBoundingClientRect().top < window.innerHeight * 0.92) return;
    const targets = each ? Array.from(el.children) : [el];
    const show = () =>
      targets.forEach((t) => {
        (t as HTMLElement).style.opacity = "";
        t.removeAttribute("data-reveal");
      });
    targets.forEach((t) => t.setAttribute("data-reveal", ""));
    let anim: ReturnType<typeof animate> | undefined;
    const io = new IntersectionObserver(
      ([entry]) => {
        if (!entry.isIntersecting) return;
        io.disconnect();
        anim = animate(targets, {
          opacity: [0, 1],
          translateY: [y, 0],
          duration: 700,
          delay: each ? stagger(70, { start: delay }) : delay,
          ease: "outExpo",
          onComplete: show,
        });
      },
      { threshold: 0, rootMargin: "0px 0px -10% 0px" },
    );
    io.observe(el);
    return () => {
      io.disconnect();
      anim?.pause();
      show();
    };
  }, [y, delay, each]);

  return (
    <Tag ref={root} className={className}>
      {children}
    </Tag>
  );
}
