from ..config import Config
from ..harness.types import Mode


def summarize(cfg: Config, examples: dict[str, list[dict]], mode: Mode) -> dict[str, str]:
    raise NotImplementedError


def run_summaries(cfg: Config, run: str, mode: Mode) -> dict:
    raise NotImplementedError
