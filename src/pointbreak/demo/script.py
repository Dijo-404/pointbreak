from pathlib import Path


def render_script(
    template: Path, reports: Path = Path("reports"), runs: Path = Path("runs")
) -> str:
    raise NotImplementedError
