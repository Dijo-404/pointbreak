"use client";

import { useEffect, useRef, type ReactNode } from "react";
import { animate } from "animejs";
import { canHover, clamp, prefersReducedMotion } from "@/lib/motion";

const BAYER = [0, 32, 8, 40, 2, 34, 10, 42, 48, 16, 56, 24, 50, 18, 58, 26, 12, 44, 4, 36, 14, 46, 6, 38, 60, 28, 52, 20, 62, 30, 54, 22, 3, 35, 11, 43, 1, 33, 9, 41, 51, 19, 59, 27, 49, 17, 57, 25, 15, 47, 7, 39, 13, 45, 5, 37, 63, 31, 55, 23, 61, 29, 53, 21];
const LO = [14, 15, 17];
const HI = [104, 110, 120];
const hash = (x: number, y: number) => {
  let h = (x * 374761393 + y * 668265263) | 0;
  h = (h ^ (h >>> 13)) * 1274126177;
  return ((h ^ (h >>> 16)) >>> 0) / 4294967295;
};

export function DitherTile({ children, className }: { children: ReactNode; className?: string }) {
  const root = useRef<HTMLSpanElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const el = root.current;
    const cv = canvas.current;
    const img = el?.querySelector("img");
    if (!el || !cv || !img || !canHover() || prefersReducedMotion()) return;
    const ctx = cv.getContext("2d", { willReadFrequently: true });
    if (!ctx) return;

    let cols = 0;
    let rows = 0;
    let cell = 2;
    let base: ImageData | null = null;
    let noise: Float32Array = new Float32Array(0);
    const state = { r: 0, fx: 0.5, fy: 0.5 };
    let anim: ReturnType<typeof animate> | undefined;
    let built = false;
    let io: IntersectionObserver | undefined;

    const build = () => {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const w = Math.max(1, Math.round(el.clientWidth * dpr));
      const h = Math.max(1, Math.round(el.clientHeight * dpr));
      if (!img.naturalWidth) return;
      cv.width = w;
      cv.height = h;
      cell = Math.round(3 * dpr);
      cols = Math.ceil(w / cell);
      rows = Math.ceil(h / cell);
      const scale = Math.max(w / img.naturalWidth, h / img.naturalHeight);
      const dw = img.naturalWidth * scale;
      const dh = img.naturalHeight * scale;
      ctx.drawImage(img, (w - dw) / 2, (h - dh) / 2, dw, dh);
      const src = ctx.getImageData(0, 0, w, h);
      base = ctx.createImageData(w, h);
      noise = new Float32Array(cols * rows);
      for (let cy = 0; cy < rows; cy++) {
        for (let cx = 0; cx < cols; cx++) {
          let darkest = 255;
          for (let y = cy * cell; y < Math.min(h, (cy + 1) * cell); y++) {
            for (let x = cx * cell; x < Math.min(w, (cx + 1) * cell); x++) {
              const i = (y * w + x) * 4;
              darkest = Math.min(darkest, 0.299 * src.data[i] + 0.587 * src.data[i + 1] + 0.114 * src.data[i + 2]);
            }
          }
          const ink = clamp((1 - darkest / 255 - 0.2) / 0.5, 0, 1);
          const on = ink > 0.06 && ink * 0.92 > BAYER[(cx & 7) + (cy & 7) * 8] / 64;
          const c = on ? HI : LO;
          for (let y = cy * cell; y < Math.min(h, (cy + 1) * cell); y++) {
            for (let x = cx * cell; x < Math.min(w, (cx + 1) * cell); x++) {
              const i = (y * w + x) * 4;
              base.data[i] = c[0];
              base.data[i + 1] = c[1];
              base.data[i + 2] = c[2];
              base.data[i + 3] = 255;
            }
          }
          noise[cy * cols + cx] = hash(cx, cy);
        }
      }
      built = true;
      render();
      el.dataset.ready = "";
    };

    const render = () => {
      if (!base) return;
      const out = new ImageData(new Uint8ClampedArray(base.data), base.width, base.height);
      if (state.r > 0) {
        const w = base.width;
        for (let cy = 0; cy < rows; cy++) {
          for (let cx = 0; cx < cols; cx++) {
            const d = Math.hypot(cx / cols - state.fx, cy / rows - state.fy) / 1.2;
            const t = clamp(d * 0.62 + noise[cy * cols + cx] * 0.38, 0, 1);
            if (state.r <= t) continue;
            for (let y = cy * cell; y < Math.min(base.height, (cy + 1) * cell); y++) {
              for (let x = cx * cell; x < Math.min(w, (cx + 1) * cell); x++) out.data[(y * w + x) * 4 + 3] = 0;
            }
          }
        }
      }
      ctx.putImageData(out, 0, 0);
    };

    const reveal = (to: number, e?: { clientX: number; clientY: number }) => {
      if (!built) return;
      if (e) {
        const r = el.getBoundingClientRect();
        state.fx = clamp((e.clientX - r.left) / r.width, 0, 1);
        state.fy = clamp((e.clientY - r.top) / r.height, 0, 1);
      }
      anim?.pause();
      anim = animate(state, { r: to, duration: to ? 620 : 420, ease: to ? "outCubic" : "inCubic", onUpdate: render });
    };

    const ready = () => {
      io = new IntersectionObserver(
        ([entry]) => {
          if (!entry.isIntersecting) return;
          io?.disconnect();
          build();
        },
        { rootMargin: "200px" },
      );
      io.observe(el);
    };
    if (img.complete && img.naturalWidth) ready();
    else img.addEventListener("load", ready, { once: true });

    const link = el.closest("a");
    const enter = (e: Event) => reveal(1, e instanceof PointerEvent ? e : undefined);
    const leave = () => reveal(0);
    const target = link ?? el;
    target.addEventListener("pointerenter", enter);
    target.addEventListener("pointerleave", leave);
    target.addEventListener("focusin", enter);
    target.addEventListener("focusout", leave);
    return () => {
      io?.disconnect();
      anim?.pause();
      img.removeEventListener("load", ready);
      target.removeEventListener("pointerenter", enter);
      target.removeEventListener("pointerleave", leave);
      target.removeEventListener("focusin", enter);
      target.removeEventListener("focusout", leave);
      delete el.dataset.ready;
    };
  }, []);

  return (
    <span ref={root} className={`relative block h-full w-full ${className ?? ""}`}>
      {children}
      <canvas ref={canvas} aria-hidden="true" className="pointer-events-none absolute inset-0 h-full w-full opacity-0 [[data-ready]>&]:opacity-100" />
    </span>
  );
}
