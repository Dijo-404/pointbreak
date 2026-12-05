export function wilson(k: number, n: number, z = 1.96): [number, number] {
  if (n === 0) return [0, 1];
  const p = k / n;
  const denom = 1 + (z * z) / n;
  const centre = (p + (z * z) / (2 * n)) / denom;
  const half = (z * Math.sqrt((p * (1 - p)) / n + (z * z) / (4 * n * n))) / denom;
  return [Math.max(0, centre - half), Math.min(1, centre + half)];
}

// Exact two-sided binomial test on discordant pairs, as in scipy binom.cdf.
export function mcnemarExact(b: number, c: number): number {
  const n = b + c;
  if (n === 0) return 1;
  let pmf = Math.pow(0.5, n);
  let cdf = 0;
  for (let i = 0; i <= Math.min(b, c); i++) {
    cdf += pmf;
    pmf = (pmf * (n - i)) / (i + 1);
  }
  return Math.min(1, 2 * cdf);
}
