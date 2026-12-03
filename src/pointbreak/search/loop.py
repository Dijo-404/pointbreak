from pathlib import Path

from ..config import Config
from ..harness.types import Evaluator


def run_search(
    cfg: Config, alias: str, run: str, evaluate: Evaluator, root: Path = Path("runs")
) -> Path:
    raise NotImplementedError
