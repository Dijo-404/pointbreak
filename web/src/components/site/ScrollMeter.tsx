"use client";

import { useEffect, useRef } from "react";
import { usePathname } from "next/navigation";

export function ScrollMeter() {
  const path = usePathname();
  const hidden = path.startsWith("/app") || path === "/login" || path === "/signup";
  const fill = useRef<HTMLSpanElement>(null);
  const label = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    if (hidden) return;
    let raf = 0;
    const update = () => {
      raf = 0;
      const max = document.documentElement.scrollHeight - window.innerHeight;
      const p = max > 0 ? Math.min(1, Math.max(0, window.scrollY / max)) : 0;
      if (fill.current) fill.current.style.transform = `scaleY(${p})`;
      if (label.current) label.current.textContent = `${Math.round(p * 100)}%`;
    };
    const queue = () => {
      if (!raf) raf = requestAnimationFrame(update);
    };
    update();
    window.addEventListener("scroll", queue, { passive: true });
    window.addEventListener("resize", queue);
    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("scroll", queue);
      window.removeEventListener("resize", queue);
    };
  }, [hidden]);

  if (hidden) return null;

  return (
    <div aria-hidden="true" className="no-print pointer-events-none fixed bottom-8 right-4 z-30 hidden flex-col items-end gap-2 xl:flex">
      <span ref={label} className="tabnum font-mono text-[10px] text-faint">
        0%
      </span>
      <span className="relative block h-28 w-px overflow-hidden bg-line-strong">
        <span ref={fill} className="absolute inset-0 origin-top bg-ink" style={{ transform: "scaleY(0)" }} />
      </span>
    </div>
  );
}
