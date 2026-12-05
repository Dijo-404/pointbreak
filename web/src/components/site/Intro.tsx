"use client";

import { useEffect, useRef } from "react";
import { Mark } from "@/components/ui/Mark";
import { ease } from "@/lib/motion";
import { scramble } from "@/lib/scramble";

const SEEN = "pb-intro";
const OUT = "cubic-bezier(0.16, 1, 0.3, 1)";
const IO = "cubic-bezier(0.65, 0, 0.35, 1)";

export function Intro() {
  const lock = useRef<HTMLDivElement>(null);
  const bg = useRef<HTMLDivElement>(null);
  const word = useRef<HTMLSpanElement>(null);
  const mask = useRef<HTMLCanvasElement>(null);
  const note = useRef<HTMLParagraphElement>(null);
  const ripple = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    const html = document.documentElement;
    if (html.dataset.intro !== "on") return;
    const box = lock.current!;
    const canvas = mask.current!;
    const anims: Animation[] = [];
    const timers: number[] = [];
    let raf = 0;
    let cancelled = false;
    let skipped = false;
    const wakers: Array<() => void> = [];

    const wait = (ms: number) =>
      new Promise<void>((resolve) => {
        if (skipped) return resolve();
        const id = window.setTimeout(resolve, ms);
        timers.push(id);
        wakers.push(() => {
          clearTimeout(id);
          resolve();
        });
      });
    const play = (el: Element, keyframes: Keyframe[], options: KeyframeAnimationOptions) => {
      const a = el.animate(keyframes, { fill: "forwards", ...options });
      anims.push(a);
      return a;
    };
    const skip = () => {
      if (skipped) return;
      skipped = true;
      anims.forEach((a) => a.finish());
      wakers.splice(0).forEach((w) => w());
    };
    window.addEventListener("pointerdown", skip);
    window.addEventListener("keydown", skip);

    const finish = () => {
      html.dataset.intro = "done";
      try {
        sessionStorage.setItem(SEEN, "1");
      } catch {}
    };

    const dissolve = (ctx: CanvasRenderingContext2D, w: number, h: number, unit: number, duration: number) =>
      new Promise<void>((resolve) => {
        const cols = Math.ceil(w / unit);
        const rows = Math.ceil(h / unit);
        const order = Array.from({ length: cols * rows }, (_, i) => i);
        for (let i = order.length - 1; i > 0; i--) {
          const j = Math.floor(Math.random() * (i + 1));
          [order[i], order[j]] = [order[j], order[i]];
        }
        let cleared = 0;
        const t0 = performance.now();
        const tick = (t: number) => {
          const p = skipped ? 1 : Math.min(1, (t - t0) / duration);
          const target = Math.floor(ease.inOut(p) * order.length);
          for (; cleared < target; cleared++) {
            const k = order[cleared];
            ctx.clearRect((k % cols) * unit, Math.floor(k / cols) * unit, unit + 0.5, unit + 0.5);
          }
          if (p < 1 && !cancelled) raf = requestAnimationFrame(tick);
          else resolve();
        };
        raf = requestAnimationFrame(tick);
      });

    const run = async () => {
      await Promise.race([document.fonts?.ready ?? Promise.resolve(), wait(900)]);
      if (cancelled) return;

      const paper = getComputedStyle(html).getPropertyValue("--paper").trim() || "#08090a";
      const rect = word.current!.getBoundingClientRect();
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.ceil(rect.width * dpr);
      canvas.height = Math.ceil(rect.height * dpr);
      const ctx = canvas.getContext("2d")!;
      ctx.scale(dpr, dpr);
      ctx.fillStyle = paper;
      ctx.fillRect(0, 0, rect.width, rect.height);
      box.classList.add("is-set");

      const [top, bottom] = Array.from(box.querySelectorAll<SVGElement>("[data-draw]"));
      const dot = box.querySelector<SVGElement>("[data-accent]");
      const draw = [{ strokeDashoffset: 1 }, { strokeDashoffset: 0 }];
      play(top, draw, { duration: 380, easing: IO });
      await wait(330);
      if (cancelled) return;

      if (dot) {
        play(
          dot,
          [
            { transform: "scale(0)", opacity: 0 },
            { transform: "scale(1.35)", opacity: 1, offset: 0.6 },
            { transform: "scale(1)", opacity: 1 },
          ],
          { duration: 380, easing: OUT },
        );
        const d = dot.getBoundingClientRect();
        const ring = ripple.current!;
        ring.style.left = `${d.left + d.width / 2}px`;
        ring.style.top = `${d.top + d.height / 2}px`;
        play(
          ring,
          [
            { transform: "translate(-50%,-50%) scale(0.4)", opacity: 0.7 },
            { transform: "translate(-50%,-50%) scale(7)", opacity: 0 },
          ],
          { duration: 900, easing: OUT },
        );
      }
      play(bottom, draw, { duration: 380, easing: IO, delay: 90 });
      await wait(330);
      if (cancelled) return;

      scramble(note.current, "Benchmark v1", { duration: 700 });
      const fontSize = parseFloat(getComputedStyle(word.current!).fontSize);
      await dissolve(ctx, rect.width, rect.height, fontSize * 0.08, 650);
      if (cancelled) return;
      canvas.style.display = "none";
      await wait(150);
      if (cancelled) return;

      const target = document.querySelector<HTMLElement>("header [data-logo]");
      html.dataset.intro = "reveal";
      const ms = skipped ? 420 : 650;
      play(bg.current!, [{ opacity: 1 }, { opacity: 0 }], { duration: ms * 0.8, easing: "linear" });
      play(note.current!, [{ opacity: 1 }, { opacity: 0 }], { duration: ms * 0.4, easing: "linear" });
      if (target) {
        const a = box.getBoundingClientRect();
        const b = target.getBoundingClientRect();
        box.style.transformOrigin = "0 0";
        play(
          box,
          [
            { transform: "translate(0,0) scale(1)" },
            { transform: `translate(${b.left - a.left}px,${b.top - a.top}px) scale(${b.width / a.width})` },
          ],
          { duration: ms, easing: OUT },
        );
        await wait(ms);
      } else {
        play(box, [{ opacity: 1 }, { opacity: 0 }], { duration: ms, easing: "linear" });
        await wait(ms);
      }
      if (!cancelled) finish();
    };

    run();
    const failsafe = window.setTimeout(() => !cancelled && finish(), 6000);
    return () => {
      cancelled = true;
      cancelAnimationFrame(raf);
      timers.forEach(clearTimeout);
      clearTimeout(failsafe);
      anims.forEach((a) => a.cancel());
      window.removeEventListener("pointerdown", skip);
      window.removeEventListener("keydown", skip);
    };
  }, []);

  return (
    <div className="intro" aria-hidden="true">
      <div className="intro-bg" ref={bg} />
      <div className="intro-lock" ref={lock}>
        <Mark className="intro-mark" />
        <span className="intro-word" ref={word}>
          Pointbreak
          <canvas ref={mask} className="intro-mask" />
        </span>
      </div>
      <p className="intro-note" ref={note} />
      <span className="intro-ripple" ref={ripple} />
    </div>
  );
}
