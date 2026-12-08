export function ticksBetween(min: number, max: number, step: number) {
  const n = Math.round((max - min) / step);
  return Array.from({ length: n + 1 }, (_, i) => Math.round((min + i * step) * 1e6) / 1e6);
}
