import Lenis from "lenis";
import { prefersReducedMotion } from "./motion";

let lenis: Lenis | null = null;

export function initScroll() {
  if (lenis || typeof window === "undefined" || prefersReducedMotion()) return () => {};
  const instance = new Lenis({ lerp: 0.11, smoothWheel: true, wheelMultiplier: 0.9 });
  lenis = instance;
  let raf = 0;
  const tick = (t: number) => {
    instance.raf(t);
    raf = requestAnimationFrame(tick);
  };
  raf = requestAnimationFrame(tick);
  return () => {
    cancelAnimationFrame(raf);
    instance.destroy();
    if (lenis === instance) lenis = null;
  };
}

export const getScroll = () => (lenis ? lenis.scroll : window.scrollY);

export function stopScroll(stop: boolean) {
  if (!lenis) return;
  if (stop) lenis.stop();
  else lenis.start();
}

const offset = () => {
  const header = document.querySelector("header");
  return (header?.getBoundingClientRect().height ?? 0) + 16;
};

export function go(target: string | HTMLElement) {
  const el = typeof target === "string" ? document.getElementById(target.replace(/^#/, "")) : target;
  if (!el) return;
  const y = el.getBoundingClientRect().top + getScroll() - offset();
  if (lenis) lenis.scrollTo(y, { duration: 1.3, easing: (t) => 1 - (1 - t) ** 4 });
  else window.scrollTo({ top: y, behavior: prefersReducedMotion() ? "auto" : "smooth" });
  window.history.replaceState(null, "", `#${el.id}`);
}

export const onGo = (id: string) => (e: { metaKey: boolean; ctrlKey: boolean; shiftKey: boolean; button: number; preventDefault: () => void }) => {
  if (e.metaKey || e.ctrlKey || e.shiftKey || e.button === 1) return;
  e.preventDefault();
  go(id);
};
