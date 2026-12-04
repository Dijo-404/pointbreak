import math

from ..stats import mcnemar

Z95 = 1.96


def paired_test(formal: list[bool], casual: list[bool]) -> dict:
    n = len(formal)
    if n != len(casual) or n == 0:
        raise ValueError(f"paired_test needs equal non-empty lists, got {n} and {len(casual)}")
    b = sum(f and not c for f, c in zip(formal, casual))
    c = sum(c and not f for f, c in zip(formal, casual))
    gap = (b - c) / n
    half = Z95 * math.sqrt((n * (b + c) - (b - c) ** 2) / n**3)
    return {
        "n": n,
        "b": b,
        "c": c,
        "formal": sum(formal) / n,
        "casual": sum(casual) / n,
        "gap": gap,
        "ci95": [max(-1.0, gap - half), min(1.0, gap + half)],
        "p_value": mcnemar(b, c),
    }
