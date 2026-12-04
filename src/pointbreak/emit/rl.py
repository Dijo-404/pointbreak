import json
from pathlib import Path

from ..families.pipenet.prompt import SYSTEM_PROMPT

PATTERNS = (
    "easy/*/task.json",
    "frontier/*/task.json",
    "beyond/*/task.json",
    "frontier/*/twin/task.json",
)


def _row(benchmark: Path, path: Path) -> dict:
    image = path.parent / "image.png"
    if not image.is_file():
        raise FileNotFoundError(f"missing image: {image}")
    record = json.loads(path.read_text(encoding="utf-8"))
    return {
        "answer": record["answer"],
        "image": image.relative_to(benchmark).as_posix(),
        "prompt": f"{SYSTEM_PROMPT}\n\n{record['question']}",
    }


def write_rl_export(benchmark: Path, out: Path) -> Path:
    rows = [_row(benchmark, p) for pattern in PATTERNS for p in benchmark.glob(pattern)]
    rows.sort(key=lambda row: row["image"])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows).encode())
    return out
