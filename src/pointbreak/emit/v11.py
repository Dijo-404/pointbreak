import json
from pathlib import Path

import typer

from .. import io
from ..build import build_task
from ..config import Config, load_config
from ..families import load_family
from ..families.base import TaskFamily
from ..rejections import muted
from . import write
from .run import run_emit

OUT = Path("benchmark") / "v1.1"
STRATEGY = "matched"
KEYS = ("tier", "x", "index", "p_hat", "twin_of", "flip")


def _share(record: dict) -> float:
    return len(record["answer"]) / len(record["scene"]["fixtures"])


def _pairs(out: Path) -> list[tuple[dict, dict]]:
    pairs = []
    for path in sorted((out / "frontier").glob("*/task.json")):
        twin = path.parent / "twin" / "task.json"
        pairs.append((json.loads(path.read_text()), json.loads(twin.read_text())))
    return pairs


def twin_rows(out: Path) -> list[dict]:
    return [
        {
            "task_id": base["task_id"],
            "twin_id": twin["task_id"],
            "flipped_valve": twin["flip"],
            "reach_base": _share(base),
            "reach_twin": _share(twin),
            "answer_change": len(set(base["answer"]) ^ set(twin["answer"])),
        }
        for base, twin in _pairs(out)
    ]


def _flipped(base: dict, twin: dict) -> list[str]:
    valves = zip(base["scene"]["valves"], twin["scene"]["valves"], strict=True)
    return [a["label"] for a, b in valves if a["closed"] != b["closed"]]


def _rebuilt(cfg: Config, family: TaskFamily, folder: Path, record: dict) -> bool:
    task = build_task(
        family, tuple(record["x"]), record["index"], cfg.global_seed, flip=record.get("flip")
    )
    fresh = io.task_record(task, **{k: record[k] for k in KEYS if k in record})
    text = json.dumps(fresh, indent=2, sort_keys=True) + "\n"
    same_image = io.png_bytes(task.image) == (folder / "image.png").read_bytes()
    return same_image and text == (folder / "task.json").read_text()


def verify(cfg: Config, out: Path, family: TaskFamily) -> dict:
    low, high = cfg.validators.reach_min, cfg.validators.reach_max
    paths = sorted(out.glob("*/*/task.json")) + sorted(out.glob("frontier/*/twin/task.json"))
    records = [(path.parent, json.loads(path.read_text())) for path in paths]
    wrong = [
        r["task_id"] for _, r in records if family.answer(r["scene"], r["question"]) != r["answer"]
    ]
    drifted = [r["task_id"] for folder, r in records if not _rebuilt(cfg, family, folder, r)]
    pairs = _pairs(out)
    off_band = [
        t["task_id"]
        for b, t in pairs
        if not (low <= _share(b) <= high and low <= _share(t) <= high)
    ]
    same = [t["task_id"] for b, t in pairs if sorted(b["answer"]) == sorted(t["answer"])]
    not_single = [t["task_id"] for b, t in pairs if _flipped(b, t) != [t["flip"]]]
    ok = not (wrong or drifted or off_band or same or not_single)
    return {
        "ok": ok,
        "twins": len(pairs),
        "twins_in_band": len(pairs) - len(off_band),
        "twins_answer_differs": len(pairs) - len(same),
        "answer_mismatches": wrong,
        "rebuilt": len(records),
        "rebuild_mismatches": drifted,
        "twins_off_band": off_band,
        "twins_same_answer": same,
        "twins_not_single_flip": not_single,
    }


def run_v11(cfg: Config, run: str = "main", reference: str = "luna", out: Path = OUT) -> dict:
    manifest = out / write.MANIFEST
    if manifest.exists() and "twin_strategy" not in json.loads(manifest.read_text()):
        raise ValueError(f"{out} holds another benchmark")
    with muted():
        run_emit(cfg, run, reference, out, STRATEGY)
        body = json.loads(manifest.read_text())
        body.update(
            twin_strategy=STRATEGY,
            twin_band=[cfg.validators.reach_min, cfg.validators.reach_max],
            twins=twin_rows(out),
            checks=verify(cfg, out, load_family(cfg)),
        )
    manifest.write_text(json.dumps(body, indent=2, sort_keys=True) + "\n")
    return body["checks"]


def main(
    run: str = "main",
    reference: str = "luna",
    seed: int | None = None,
    out: Path = OUT,
    config: Path = Path("config.yaml"),
) -> None:
    cfg = load_config(config)
    if seed is not None:
        cfg = cfg.model_copy(update={"global_seed": seed})
    checks = run_v11(cfg, run, reference, out)
    typer.echo(json.dumps(checks, indent=2, sort_keys=True))
    if not checks["ok"]:
        raise typer.Exit(1)


if __name__ == "__main__":
    typer.run(main)
