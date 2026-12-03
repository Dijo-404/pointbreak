import math

from scipy.stats import binom


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def brier(p: list[float], y: list[int]) -> float:
    return sum((pi - yi) ** 2 for pi, yi in zip(p, y, strict=True)) / len(p)


def reliability_bins(p: list[float], y: list[int], bins: int = 4) -> list[dict]:
    out = []
    for i in range(bins):
        lo, hi = i / bins, (i + 1) / bins
        idx = [j for j, pj in enumerate(p) if lo <= pj < hi or (i == bins - 1 and pj == 1.0)]
        n = len(idx)
        k = sum(y[j] for j in idx)
        out.append(
            {
                "lo": lo,
                "hi": hi,
                "n": n,
                "mean_p": sum(p[j] for j in idx) / n if n else None,
                "acc": k / n if n else None,
                "wilson": list(wilson(k, n)),
            }
        )
    return out


def mcnemar(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2 * float(binom.cdf(min(b, c), n, 0.5)))
