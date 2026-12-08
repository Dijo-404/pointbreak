"use client";

import { useEffect, useRef } from "react";
import { canHover, damp, prefersReducedMotion } from "@/lib/motion";
import { scramble } from "@/lib/scramble";

const TARGET =
  "a[href], button:not(:disabled), summary, [role='button'], [role='tab'], select:not(:disabled), label:has(input:is([type='checkbox'], [type='radio']):not(:disabled)), [data-cursor]";
const FIELD = "input:not([type='radio'], [type='checkbox'], [type='button'], [type='submit']), textarea, [contenteditable='true']";
const MAX_W = 420;
const MAX_H = 220;
const PAD = 4;

export function Pointer() {
  const lens = useRef<HTMLDivElement>(null);
  const tag = useRef<HTMLDivElement>(null);
  const label = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    if (!canHover()) return;
    const lensEl = lens.current!;
    const tagEl = tag.current!;
    const labelEl = label.current!;
    const calm = prefersReducedMotion();

    const cur = { x: 0, y: 0, w: 0, h: 0, r: 0, a: 0, k: 1, tx: 0, ty: 0 };
    const goal = { x: 0, y: 0, w: 0, h: 0, r: 0, a: 0, k: 1 };
    let pointer = { x: -100, y: -100 };
    let target: Element | null = null;
    let box: DOMRect | null = null;
    let modal: Element | null = null;
    let text = "";
    let placed = false;
    let dirty = false;
    let raf = 0;
    let last = 0;

    const pick = (node: Element | null) => {
      if (!node || node.closest(FIELD) || node.closest("[data-no-lens]")) return null;
      return node.closest(TARGET);
    };

    const show = (el: HTMLElement) => {
      el.hidePopover?.();
      el.showPopover?.();
    };
    const raise = () => {
      const open = document.querySelector("dialog:modal");
      if (open === modal) return;
      modal = open;
      if (open) [lensEl, tagEl].forEach(show);
    };

    const aim = (node: Element | null) => {
      raise();
      const next = pick(node);
      target = next;
      const copy = next?.closest("[data-cursor]")?.getAttribute("data-cursor") ?? "";
      if (copy !== text) {
        text = copy;
        if (copy) scramble(labelEl, copy, { duration: 360 });
      }
      tagEl.classList.toggle("is-on", Boolean(copy));
    };

    const measure = () => {
      box = null;
      if (!target) return (goal.a = 0);
      const rects = [...target.getClientRects()];
      const rect = rects.find((r) => pointer.x >= r.left && pointer.x <= r.right && pointer.y >= r.top && pointer.y <= r.bottom) ?? rects[0];
      if (!rect || rect.width > MAX_W || rect.height > MAX_H || rect.width < 2) return (goal.a = 0);
      const style = getComputedStyle(target);
      const radius = parseFloat(style.borderTopLeftRadius) || 0;
      const boxed = parseFloat(style.borderTopWidth) > 0 || !/rgba\(0, 0, 0, 0\)|transparent/.test(style.backgroundColor);
      const pad = boxed ? 0 : PAD;
      box = rect;
      goal.w = rect.width + pad * 2;
      goal.h = rect.height + pad * 2;
      goal.x = rect.left + rect.width / 2;
      goal.y = rect.top + rect.height / 2;
      goal.r = Math.min(radius + pad, goal.h / 2);
      goal.a = 1;
    };

    const frame = (t: number) => {
      const dt = Math.min(0.05, last ? (t - last) / 1000 : 0.016);
      last = t;
      if (dirty) {
        dirty = false;
        aim(document.elementFromPoint(pointer.x, pointer.y));
      }
      measure();
      const snap = calm || !cur.a;
      const move = snap ? 1 : damp(22, dt);
      const size = snap ? 1 : damp(16, dt);
      cur.x += (goal.x - cur.x) * move;
      cur.y += (goal.y - cur.y) * move;
      cur.w += (goal.w - cur.w) * size;
      cur.h += (goal.h - cur.h) * size;
      cur.r += (goal.r - cur.r) * size;
      cur.k += (goal.k - cur.k) * damp(24, dt);
      cur.a += (goal.a - cur.a) * damp(goal.a > cur.a ? 20 : 14, dt);
      if (cur.a < 0.01 && !goal.a) cur.a = 0;

      const tw = tagEl.offsetWidth;
      const th = tagEl.offsetHeight;
      const flip = pointer.x + 18 + tw > window.innerWidth - 8;
      let tx = flip ? pointer.x - 14 - tw : pointer.x + 18;
      let ty = Math.min(pointer.y + 20, window.innerHeight - 36);
      if (box && text) {
        tx = Math.min(Math.max(box.left, 8), window.innerWidth - tw - 8);
        ty = box.bottom + 8 + th > window.innerHeight - 8 ? box.top - 8 - th : box.bottom + 8;
      }
      if (!placed) {
        cur.tx = tx;
        cur.ty = ty;
        placed = true;
      }
      const follow = calm ? 1 : damp(16, dt);
      cur.tx += (tx - cur.tx) * follow;
      cur.ty += (ty - cur.ty) * follow;

      const near = (k: "x" | "y" | "w" | "h" | "r") => Math.abs(goal[k] - cur[k]) < 0.2;
      const settled =
        near("x") &&
        near("y") &&
        near("w") &&
        near("h") &&
        near("r") &&
        Math.abs(goal.k - cur.k) < 0.002 &&
        Math.abs(goal.a - cur.a) < 0.01 &&
        Math.abs(tx - cur.tx) < 0.2 &&
        Math.abs(ty - cur.ty) < 0.2;
      if (settled) Object.assign(cur, goal, { tx, ty });

      lensEl.style.width = `${cur.w.toFixed(1)}px`;
      lensEl.style.height = `${cur.h.toFixed(1)}px`;
      lensEl.style.borderRadius = `${cur.r.toFixed(1)}px`;
      lensEl.style.opacity = cur.a.toFixed(3);
      lensEl.style.transform = `translate3d(${(cur.x - cur.w / 2).toFixed(1)}px,${(cur.y - cur.h / 2).toFixed(1)}px,0) scale(${cur.k.toFixed(3)})`;
      tagEl.style.transform = `translate3d(${cur.tx.toFixed(1)}px,${cur.ty.toFixed(1)}px,0)`;
      raf = settled && !dirty ? 0 : requestAnimationFrame(frame);
    };

    const wake = () => {
      if (!raf) {
        last = 0;
        raf = requestAnimationFrame(frame);
      }
    };

    const onMove = (e: PointerEvent) => {
      if (e.pointerType !== "mouse") return;
      pointer = { x: e.clientX, y: e.clientY };
      aim(e.target as Element | null);
      wake();
    };
    const onDown = (e: PointerEvent) => {
      if (e.pointerType !== "mouse") return;
      goal.k = 0.95;
      wake();
    };
    const onUp = () => {
      goal.k = 1;
      wake();
    };
    const recheck = () => {
      dirty = true;
      wake();
    };
    const onLeave = (e: MouseEvent) => {
      if (e.relatedTarget) return;
      target = null;
      text = "";
      tagEl.classList.remove("is-on");
      goal.a = 0;
      wake();
    };

    [lensEl, tagEl].forEach(show);
    document.addEventListener("pointermove", onMove, { passive: true });
    document.addEventListener("pointerdown", onDown, { passive: true });
    document.addEventListener("pointerup", onUp, { passive: true });
    const observer = new MutationObserver(recheck);
    document.addEventListener("scroll", recheck, { passive: true, capture: true });
    document.addEventListener("close", recheck, true);
    document.addEventListener("mouseout", onLeave);
    observer.observe(document.body, { childList: true, subtree: true });
    const onBlur = () => onLeave({ relatedTarget: null } as MouseEvent);
    window.addEventListener("blur", onBlur);
    return () => {
      cancelAnimationFrame(raf);
      observer.disconnect();
      window.removeEventListener("blur", onBlur);
      [lensEl, tagEl].forEach((el) => el.hidePopover?.());
      document.removeEventListener("pointermove", onMove);
      document.removeEventListener("pointerdown", onDown);
      document.removeEventListener("pointerup", onUp);
      document.removeEventListener("scroll", recheck, { capture: true });
      document.removeEventListener("close", recheck, true);
      document.removeEventListener("mouseout", onLeave);
    };
  }, []);

  return (
    <>
      <div ref={lens} popover="manual" className="pointer-lens" aria-hidden="true" />
      <div ref={tag} popover="manual" className="pointer-tag" aria-hidden="true">
        <span ref={label} />
      </div>
    </>
  );
}
