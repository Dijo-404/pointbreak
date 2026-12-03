import hashlib


def task_seed(family: str, x: tuple[float, ...], index: int, global_seed: int) -> int:
    key = f"{family}|{','.join(f'{v:.6f}' for v in x)}|{index}|{global_seed}"
    return int.from_bytes(hashlib.sha256(key.encode()).digest()[:8], "big")
