def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    raise NotImplementedError


def brier(p: list[float], y: list[int]) -> float:
    raise NotImplementedError


def reliability_bins(p: list[float], y: list[int], bins: int = 4) -> list[dict]:
    raise NotImplementedError


def mcnemar(b: int, c: int) -> float:
    raise NotImplementedError
