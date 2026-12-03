import hashlib
import io
import json
from pathlib import Path

from PIL import Image

from .families.base import Task


def png_bytes(image: Image.Image) -> bytes:
    buf = io.BytesIO()
    image.convert("RGB").save(buf, format="PNG", compress_level=6, pnginfo=None)
    return buf.getvalue()


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def task_record(task: Task, **extra) -> dict:
    record = {
        "task_id": task.task_id,
        "family": task.family,
        "seed": task.seed,
        "params": task.params,
        "question": task.question,
        "answer": task.answer,
        "image_sha256": sha256(png_bytes(task.image)),
        "scene": task.scene,
    }
    record.update(extra)
    return record


def save_task(task: Task, folder: Path, **extra) -> dict:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "image.png").write_bytes(png_bytes(task.image))
    record = task_record(task, **extra)
    (folder / "task.json").write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    return record
