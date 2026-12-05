"use client";

import { useRef, useState, type ReactNode } from "react";
import { Button } from "@/components/ui";
import { saveBlob } from "./download";

const SCALE = 2;

async function svgToPng(svg: SVGSVGElement): Promise<Blob> {
  const clone = svg.cloneNode(true) as SVGSVGElement;
  const live = [svg, ...svg.querySelectorAll<SVGElement>("*")];
  const copies = [clone, ...clone.querySelectorAll<SVGElement>("*")];
  const props = ["fill", "stroke", "stroke-width", "stroke-dasharray", "stroke-dashoffset", "font-family", "font-size", "font-weight", "text-anchor", "opacity"];
  live.forEach((el, i) => {
    const cs = getComputedStyle(el);
    copies[i].setAttribute("style", props.map((p) => `${p}:${cs.getPropertyValue(p)}`).join(";"));
  });

  const { width, height } = svg.viewBox.baseVal;
  clone.setAttribute("xmlns", "http://www.w3.org/2000/svg");
  clone.setAttribute("width", String(width * SCALE));
  clone.setAttribute("height", String(height * SCALE));
  const img = new Image();
  img.src = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(new XMLSerializer().serializeToString(clone))}`;
  await img.decode();

  const canvas = document.createElement("canvas");
  canvas.width = width * SCALE;
  canvas.height = height * SCALE;
  const ctx = canvas.getContext("2d");
  if (!ctx) throw new Error("no canvas context");
  ctx.fillStyle = getComputedStyle(document.body).backgroundColor;
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
  return new Promise((resolve, reject) =>
    canvas.toBlob((b) => (b ? resolve(b) : reject(new Error("PNG encoding failed"))), "image/png"),
  );
}

export function ChartDownload({ name, children }: { name: string; children: ReactNode }) {
  const box = useRef<HTMLDivElement>(null);
  const [error, setError] = useState(false);

  const save = async () => {
    const svg = box.current?.querySelector<SVGSVGElement>("svg[role='img']");
    if (!svg) return setError(true);
    try {
      saveBlob(name, await svgToPng(svg));
      setError(false);
    } catch {
      setError(true);
    }
  };

  return (
    <div className="space-y-3">
      <div ref={box}>{children}</div>
      <div className="no-print flex flex-wrap items-center justify-end gap-3">
        {error ? <span role="status" className="text-sm text-bad">PNG export failed in this browser. Use a screenshot.</span> : null}
        <Button variant="secondary" onClick={save}>
          Download chart as PNG
        </Button>
      </div>
    </div>
  );
}
