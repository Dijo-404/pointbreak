import { prefersReducedMotion } from "./motion";

const POOL = "ABCDEFGHJKLMNPQRSTUVWXYZ0123456789#%&+=/<>";
const pick = (c: string) => {
  const g = POOL[(Math.random() * POOL.length) | 0];
  return c === c.toLowerCase() ? g.toLowerCase() : g;
};
const running = new WeakMap<HTMLElement, () => void>();

export function scramble(el: HTMLElement | null, text: string, { duration = 520, rate = 50 } = {}) {
  if (!el) return () => {};
  running.get(el)?.();
  el.textContent = text;
  if (prefersReducedMotion() || !text) return () => {};
  const rect = el.getBoundingClientRect();
  el.style.display = "inline-block";
  el.style.width = `${rect.width}px`;
  el.style.height = `${rect.height}px`;
  el.style.overflow = "hidden";
  const chars = [...text];
  const lock = chars.map(() => 0.3 + Math.random() * 0.7);
  const t0 = performance.now();
  let lastSwap = 0;
  let raf = 0;
  const reset = () => {
    el.style.width = "";
    el.style.height = "";
    el.style.overflow = "";
    el.style.display = "";
    running.delete(el);
  };
  const tick = (t: number) => {
    const p = Math.min(1, (t - t0) / duration);
    if (t - lastSwap >= rate || p === 1) {
      lastSwap = t;
      el.textContent = chars.map((c, i) => (c === " " || p >= lock[i] ? c : pick(c))).join("");
    }
    if (p < 1) raf = requestAnimationFrame(tick);
    else reset();
  };
  raf = requestAnimationFrame(tick);
  const cancel = () => {
    cancelAnimationFrame(raf);
    el.textContent = text;
    reset();
  };
  running.set(el, cancel);
  return cancel;
}
