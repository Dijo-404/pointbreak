from pathlib import Path

from ..config import Config
from .figures import accuracy_figure, contour_figure, reliability_figure
from .tables import fill_readme


def run_report(cfg: Config, run: str) -> None:
    run_dir = Path("runs") / run
    accuracy_figure(cfg, run_dir)
    contour_figure(cfg, run_dir)
    reliability_figure(cfg, run_dir)
    fill_readme(cfg, run_dir)
