from pathlib import Path

from ..config import Config
from ..harness.types import Mode


def extract_patterns(cfg: Config, mode: Mode, root: Path = Path("phrasing")) -> list[dict]:
    raise NotImplementedError
