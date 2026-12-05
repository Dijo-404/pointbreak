"use client";

import { useEffect, useRef } from "react";
import { animate, createTimeline, spring, svg, utils } from "animejs";
import { Mark } from "@/components/ui/Mark";
import { scramble } from "@/lib/scramble";

const SEEN = "pb-intro";
const FAILSAFE = 6500;
const SCROLL_KEYS = new Set([" ", "PageDown", "PageUp", "ArrowDown", "ArrowUp", "End", "Home"]);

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
    html.dataset.introRun = "1";
    const box = lock.current!;
    const canvas = mask.current!;
    const wordEl = word.current!;
    const noteEl = note.current!;
    const ring = ripple.current!;
    const [topPath, bottomPath] = Array.from(box.querySelectorAll<SVGPathElement>("[data-draw]"));
    const dot = box.querySelector<SVGCircleElement>("[data-accent]")!;

    let alive = true;
    let handed = false;
    let tl: ReturnType<typeof createTimeline> | undefined;
    const running: Array<{ pause: () => unknown }> = [];
    const timers: number[] = [];

    const finish = () => {
      if (!alive) return;
      html.dataset.intro = "done";
      try {
        sessionStorage.setItem(SEEN, "1");
      } catch {}
    };

    const handoff = (fast = false) => {
      if (handed || !alive) return;
      handed = true;
      window.removeEventListener("pointerdown", skip);
      window.removeEventListener("keydown", skip);
      if (tl) tl.seek(tl.duration).pause();
      else {
        box.classList.add("is-set");
        utils.set(dot, { scale: 1, opacity: 1 });
      }
      utils.set(ring, { opacity: 0 });
      canvas.style.display = "none";
      html.dataset.intro = "reveal";
      const ms = fast ? 320 : 520;
      const target = document.querySelector<HTMLElement>("header [data-logo]");
      running.push(animate(bg.current!, { opacity: [1, 0], duration: ms * 0.8, ease: "linear" }));
      running.push(animate(noteEl, { opacity: [1, 0], duration: ms * 0.4, ease: "linear" }));
      if (!target) {
        running.push(animate(box, { opacity: [1, 0], duration: ms, ease: "linear", onComplete: finish }));
        return;
      }
      const from = box.getBoundingClientRect();
      const to = target.getBoundingClientRect();
      running.push(
        animate(box, {
          translateX: [0, to.left + to.width / 2 - (from.left + from.width / 2)],
          translateY: [0, to.top + to.height / 2 - (from.top + from.height / 2)],
          scale: [1, to.width / from.width],
          duration: ms,
          ease: "inOutQuad",
          onComplete: finish,
        }),
      );
    };

    const skip = (e: Event) => {
      if (e instanceof KeyboardEvent && SCROLL_KEYS.has(e.key)) e.preventDefault();
      handoff(true);
    };
    window.addEventListener("pointerdown", skip);
    window.addEventListener("keydown", skip);

    const run = async () => {
      await Promise.race([
        document.fonts?.ready ?? Promise.resolve(),
        new Promise<void>((resolve) => timers.push(window.setTimeout(resolve, 900))),
      ]);
      if (!alive || handed) return;

      const rect = wordEl.getBoundingClientRect();
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.ceil(rect.width * dpr);
      canvas.height = Math.ceil(rect.height * dpr);
      const ctx = canvas.getContext("2d")!;
      ctx.scale(dpr, dpr);
      ctx.fillStyle = getComputedStyle(html).getPropertyValue("--paper").trim() || "#08090a";
      ctx.fillRect(0, 0, rect.width, rect.height);

      const unit = parseFloat(getComputedStyle(wordEl).fontSize) * 0.08;
      const cols = Math.ceil(rect.width / unit);
      const order = Array.from({ length: cols * Math.ceil(rect.height / unit) }, (_, i) => i);
      for (let i = order.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        [order[i], order[j]] = [order[j], order[i]];
      }
      let cleared = 0;
      const wipe = { p: 0 };
      const clearCells = () => {
        const target = Math.floor(wipe.p * order.length);
        for (; cleared < target; cleared++) {
          const k = order[cleared];
          ctx.clearRect((k % cols) * unit, Math.floor(k / cols) * unit, unit + 0.5, unit + 0.5);
        }
      };

      const [topDraw] = svg.createDrawable(topPath);
      const [bottomDraw] = svg.createDrawable(bottomPath);
      utils.set([topPath, bottomPath], { opacity: 1 });
      utils.set([topDraw, bottomDraw], { draw: "0 0" });
      utils.set(dot, { scale: 0, opacity: 0 });
      utils.set(ring, { scale: 0.4, opacity: 0 });
      const dotBox = dot.getBoundingClientRect();
      ring.style.left = `${dotBox.left + dotBox.width / 2}px`;
      ring.style.top = `${dotBox.top + dotBox.height / 2}px`;
      box.classList.add("is-set");

      tl = createTimeline({ defaults: { ease: "outExpo" } })
        .add(topDraw, { draw: ["0 0", "0 1"], duration: 420, ease: "inOutQuad" }, 0)
        .add(dot, { scale: [0, 1], opacity: [0, 1], duration: 600, ease: spring({ bounce: 0.4, duration: 600 }) }, 380)
        .add(ring, { scale: [0.4, 7], opacity: [0.7, 0], duration: 900 }, 380)
        .add(bottomDraw, { draw: ["0 0", "0 1"], duration: 420, ease: "inOutQuad" }, 600)
        .call(() => scramble(noteEl, "Benchmark v1", { duration: 700 }), 900)
        .add(wipe, { p: [0, 1], duration: 650, ease: "inOutQuad", onUpdate: clearCells }, 950)
        .call(() => handoff(), 1600);
    };

    run();
    timers.push(window.setTimeout(finish, FAILSAFE));

    return () => {
      alive = false;
      timers.forEach(clearTimeout);
      tl?.pause();
      running.forEach((a) => a.pause());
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
