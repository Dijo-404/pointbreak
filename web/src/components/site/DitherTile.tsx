"use client";

import { useEffect, useRef, type ReactNode } from "react";
import { animate } from "animejs";
import { canHover, clamp, prefersReducedMotion } from "@/lib/motion";

const BAYER = [0, 32, 8, 40, 2, 34, 10, 42, 48, 16, 56, 24, 50, 18, 58, 26, 12, 44, 4, 36, 14, 46, 6, 38, 60, 28, 52, 20, 62, 30, 54, 22, 3, 35, 11, 43, 1, 33, 9, 41, 51, 19, 59, 27, 49, 17, 57, 25, 15, 47, 7, 39, 13, 45, 5, 37, 63, 31, 55, 23, 61, 29, 53, 21];
const LO = "rgb(14 15 17)";
const HI = "rgb(104 110 120)";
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

    let cell = 3;
    let cols = 0;
    let rows = 0;
    let on = new Uint8Array(0);
    let open = new Uint8Array(0);
    let noise = new Float32Array(0);
    let thr = new Float32Array(0);
    const state = { r: 0, fx: 0.5, fy: 0.5 };
    let anim: ReturnType<typeof animate> | undefined;
    let built = false;
    let pending = 0;
    let io: IntersectionObserver | undefined;

    const aim = () => {
      for (let cy = 0; cy < rows; cy++) {
        for (let cx = 0; cx < cols; cx++) {
          const i = cy * cols + cx;
          const d = Math.hypot(cx / cols - state.fx, cy / rows - state.fy) / 1.2;
          thr[i] = clamp(d * 0.62 + noise[i] * 0.38, 0, 1);
        }
      }
    };

    const build = () => {
      const w = Math.max(1, Math.round(el.clientWidth));
      const h = Math.max(1, Math.round(el.clientHeight));
      if (!img.naturalWidth) return;
      cv.width = w;
      cv.height = h;
      cell = Math.min(w, h) < 160 ? 2 : 3;
      cols = Math.ceil(w / cell);
      rows = Math.ceil(h / cell);
      const scale = Math.max(w / img.naturalWidth, h / img.naturalHeight);
      const dw = img.naturalWidth * scale;
      const dh = img.naturalHeight * scale;
      ctx.drawImage(img, (w - dw) / 2, (h - dh) / 2, dw, dh);
      const src = ctx.getImageData(0, 0, w, h).data;
      const lum = new Float32Array(cols * rows);
      noise = new Float32Array(cols * rows);
      thr = new Float32Array(cols * rows);
      on = new Uint8Array(cols * rows);
      open = new Uint8Array(cols * rows);
      for (let cy = 0; cy < rows; cy++) {
        for (let cx = 0; cx < cols; cx++) {
          let lo = 255;
          for (let y = cy * cell; y < Math.min(h, (cy + 1) * cell); y++) {
            for (let x = cx * cell; x < Math.min(w, (cx + 1) * cell); x++) {
              const i = (y * w + x) * 4;
              lo = Math.min(lo, 0.299 * src[i] + 0.587 * src[i + 1] + 0.114 * src[i + 2]);
            }
          }
          lum[cy * cols + cx] = lo;
          noise[cy * cols + cx] = hash(cx, cy);
        }
      }
      const sorted = lum.slice().sort();
      const paper = sorted[Math.floor(sorted.length * 0.5)];
      const dark = sorted[Math.floor(sorted.length * 0.04)];
      // Floor the range so a near-blank tile does not stretch faint grey into ink.
      const range = Math.max(48, paper - dark);
      ctx.fillStyle = LO;
      ctx.fillRect(0, 0, w, h);
      ctx.fillStyle = HI;
      for (let cy = 0; cy < rows; cy++) {
        for (let cx = 0; cx < cols; cx++) {
          const ink = clamp((paper - lum[cy * cols + cx]) / range, 0, 1);
          if (ink > 0.35 || (ink > 0.06 && ink * 0.92 > BAYER[(cx & 7) + (cy & 7) * 8] / 64)) {
            on[cy * cols + cx] = 1;
            ctx.fillRect(cx * cell, cy * cell, cell, cell);
          }
        }
      }
      aim();
      built = true;
      render();
      el.dataset.ready = "";
      if (pending) reveal(1);
    };

    const render = () => {
      for (let i = 0; i < open.length; i++) {
        const want = state.r > thr[i] ? 1 : 0;
        if (want === open[i]) continue;
        open[i] = want;
        const x = (i % cols) * cell;
        const y = Math.floor(i / cols) * cell;
        if (want) {
          ctx.clearRect(x, y, cell, cell);
        } else {
          ctx.fillStyle = on[i] ? HI : LO;
          ctx.fillRect(x, y, cell, cell);
        }
      }
    };

    const reveal = (to: number, e?: { clientX: number; clientY: number }) => {
      pending = to;
      if (!built) return;
      if (e) {
        const r = el.getBoundingClientRect();
        state.fx = clamp((e.clientX - r.left) / r.width, 0, 1);
        state.fy = clamp((e.clientY - r.top) / r.height, 0, 1);
        aim();
      }
      anim?.pause();
      anim = animate(state, { r: to, duration: to ? 620 : 420, ease: to ? "outCubic" : "inCubic", onUpdate: render });
    };

    let resizing = 0;
    const ro = new ResizeObserver(() => {
      if (!built) return;
      clearTimeout(resizing);
      resizing = window.setTimeout(() => {
        if (Math.round(el.clientWidth) === cv.width && Math.round(el.clientHeight) === cv.height) return;
        anim?.pause();
        build();
      }, 100);
    });
    ro.observe(el);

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
      ro.disconnect();
      clearTimeout(resizing);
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
      <canvas ref={canvas} aria-hidden="true" className="pointer-events-none absolute inset-0 h-full w-full opacity-0 [image-rendering:pixelated] [[data-ready]>&]:opacity-100" />
    </span>
  );
}
