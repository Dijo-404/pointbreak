import json
import os
import platform
import subprocess
import warnings
from importlib.metadata import version
from pathlib import Path

from .. import io
from ..config import Config
from .types import Entry

TIERS = ["easy", "frontier", "beyond"]
PACKAGES = [
    "networkx",
    "numpy",
    "scipy",
    "statsmodels",
    "pillow",
    "opencv-python-headless",
    "matplotlib",
    "pandas",
    "pyarrow",
    "pydantic",
]
PACKAGE_DIR = Path(__file__).resolve().parents[1]
MANIFEST = "manifest.json"


def write_benchmark(cfg: Config, entries: list[Entry], fits: dict[str, dict], out: Path) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    ordered = sorted(entries, key=lambda e: (TIERS.index(e.tier), e.task.task_id))
    for entry in ordered:
        folder = out / entry.tier / entry.task.task_id
        io.save_task(
            entry.task,
            folder,
            tier=entry.tier,
            x=list(entry.x),
            index=entry.index,
            p_hat=entry.p_hat,
        )
        if entry.twin is not None:
            io.save_task(
                entry.twin,
                folder / "twin",
                tier="frontier",
                x=list(entry.x),
                index=entry.index,
                p_hat=entry.p_hat,
                twin_of=entry.task.task_id,
                flip=entry.flip,
            )
    manifest = _manifest(cfg, fits, out)
    (out / MANIFEST).write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return out


def _manifest(cfg: Config, fits: dict[str, dict], out: Path) -> dict:
    return {
        "global_seed": cfg.global_seed,
        "git_commit": _git_commit(),
        "config_sha256": io.sha256(Path("config.yaml").read_bytes()),
        "python": platform.python_version(),
        "packages": {name: version(name) for name in PACKAGES},
        "models": {
            alias: {
                "id": cfg.models[alias].id,
                "coef": fits[alias]["coef"],
                "pointbreaks": fits[alias]["pointbreaks"],
            }
            for alias in cfg.vision_models()
        },
        "files": _file_hashes(out),
    }


def _git_commit() -> str:
    if os.environ.get("GIT_COMMIT"):
        return os.environ["GIT_COMMIT"]
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=PACKAGE_DIR,
            capture_output=True,
            text=True,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        warnings.warn("git commit unknown: set GIT_COMMIT to record it", stacklevel=2)
        return "unknown"
    return result.stdout.strip()


def _file_hashes(out: Path) -> dict[str, str]:
    return {
        path.relative_to(out).as_posix(): io.sha256(path.read_bytes())
        for path in sorted(out.rglob("*"))
        if path.is_file() and path != out / MANIFEST
    }
