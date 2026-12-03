from pathlib import Path

from ..config import Config
from .types import Entry


def write_benchmark(cfg: Config, entries: list[Entry], fits: dict[str, dict], out: Path) -> Path:
    raise NotImplementedError
