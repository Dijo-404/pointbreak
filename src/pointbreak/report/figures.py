from pathlib import Path

from ..config import Config


def accuracy_figure(cfg: Config, run_dir: Path) -> Path:
    raise NotImplementedError


def contour_figure(cfg: Config, run_dir: Path) -> Path:
    raise NotImplementedError


def reliability_figure(cfg: Config, run_dir: Path) -> Path:
    raise NotImplementedError
