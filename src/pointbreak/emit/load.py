import json
from pathlib import Path

from PIL import Image

from .. import io
from ..families.base import Task, TaskFamily
from .write import MANIFEST, TIERS


def load_benchmark(path: Path, family: TaskFamily) -> list[Task]:
    _verify_files(path)
    return [_read(folder, family)[0] for _, folder in _task_folders(path)]


def frontier_set(path: Path, family: TaskFamily, n: int) -> list[Task]:
    _verify_files(path)
    mains, twins = [], []
    for kind, folder in _task_folders(path):
        if kind == "frontier":
            mains.append(_read(folder, family))
        elif kind == "twin":
            twins.append(_read(folder, family))
    mains.sort(key=lambda pair: pair[0].task_id)
    twins.sort(key=lambda pair: pair[1]["twin_of"])
    tasks = [task for task, _ in mains + twins]
    if len(tasks) < n:
        raise ValueError(f"frontier_set needs {n} tasks, benchmark has {len(tasks)}")
    return tasks[:n]


def _verify_files(path: Path) -> None:
    manifest = json.loads((path / MANIFEST).read_text())
    for rel, digest in manifest["files"].items():
        file = path / rel
        if not file.is_file() or io.sha256(file.read_bytes()) != digest:
            raise ValueError(f"benchmark file missing or changed: {rel}")


def _task_folders(path: Path) -> list[tuple[str, Path]]:
    found = []
    for tier in TIERS:
        for folder in sorted(p for p in (path / tier).glob("*") if p.is_dir()):
            found.append((tier, folder))
            if tier == "frontier" and (folder / "twin").is_dir():
                found.append(("twin", folder / "twin"))
    return found


def _read(folder: Path, family: TaskFamily) -> tuple[Task, dict]:
    record = json.loads((folder / "task.json").read_text())
    with Image.open(folder / "image.png") as opened:
        image = opened.copy()
    task = Task(
        task_id=record["task_id"],
        family=family.name,
        params=record["params"],
        seed=record["seed"],
        scene=record["scene"],
        question=record["question"],
        answer=record["answer"],
        image=image,
    )
    if family.answer(task.scene, task.question) != task.answer:
        raise ValueError(f"answer mismatch for task {task.task_id}")
    return task, record
