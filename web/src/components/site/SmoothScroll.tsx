"use client";

import { useEffect } from "react";
import { usePathname } from "next/navigation";
import { initScroll } from "@/lib/scroll";

export function SmoothScroll() {
  const path = usePathname();
  const smooth = !path.startsWith("/app");

  useEffect(() => (smooth ? initScroll() : undefined), [smooth]);

  return null;
}
