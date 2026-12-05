import { useEffect, useRef, type RefObject } from "react";

export function useReveal<T extends Element>(
  ref: RefObject<T | null>,
  onEnter: (el: T) => void | (() => void),
  { threshold = 0.35, margin = "0px" } = {},
) {
  const enter = useRef(onEnter);
  useEffect(() => {
    enter.current = onEnter;
  });

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    let undo: void | (() => void);
    const io = new IntersectionObserver(
      ([entry]) => {
        if (!entry.isIntersecting) return;
        io.disconnect();
        undo = enter.current(el);
      },
      { threshold, rootMargin: margin },
    );
    io.observe(el);
    return () => {
      io.disconnect();
      if (typeof undo === "function") undo();
    };
  }, [ref, threshold, margin]);
}
