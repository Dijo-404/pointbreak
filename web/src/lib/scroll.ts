import Lenis from "lenis";
import { prefersReducedMotion } from "./motion";

let lenis: Lenis | null = null;

export function initScroll() {
  if (lenis || typeof window === "undefined" || prefersReducedMotion()) return () => {};
  const instance = new Lenis({
    // html is h-full, so only body grows with the page; Lenis must watch it to keep its scroll limit current.
    content: document.body,
    lerp: 0.11,
    smoothWheel: true,
    wheelMultiplier: 0.9,
    autoRaf: true,
    allowNestedScroll: true,
    stopInertiaOnNavigate: true,
    prevent: (node) => document.documentElement.dataset.intro === "on" || node.closest("dialog[open]") !== null,
  });
  lenis = instance;
  const settle = () => instance.scrollTo(instance.actualScroll, { immediate: true, force: true });
  window.addEventListener("popstate", settle);
  return () => {
    window.removeEventListener("popstate", settle);
    instance.destroy();
    if (lenis === instance) lenis = null;
  };
}

const getScroll = () => (lenis ? lenis.scroll : window.scrollY);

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
