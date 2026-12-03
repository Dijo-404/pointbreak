from pathlib import Path

from ..config import Config


def crawl(cfg: Config, out: Path = Path("phrasing")) -> int:
    raise NotImplementedError
