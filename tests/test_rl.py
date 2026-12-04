import json
from pathlib import Path

import pytest
from PIL import Image

from pointbreak.emit.rl import write_rl_export
from pointbreak.families.pipenet.prompt import SYSTEM_PROMPT


def add_task(folder: Path, task_id: str, answer: list[str]) -> None:
    folder.mkdir(parents=True)
    record = {"task_id": task_id, "question": f"question {task_id}?", "answer": answer}
    (folder / "task.json").write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    Image.new("RGB", (4, 4)).save(folder / "image.png")


@pytest.fixture
def bench(tmp_path):
    root = tmp_path / "bench"
    add_task(root / "frontier" / "ccc", "ccc", ["F2", "F5"])
    add_task(root / "frontier" / "ccc" / "twin", "ttt", ["F2"])
    add_task(root / "easy" / "aaa", "aaa", [])
    add_task(root / "beyond" / "bbb", "bbb", ["F1"])
    (root / "manifest.json").write_text("{}")
    return root


def test_writes_one_sorted_line_per_task_including_twins(bench, tmp_path):
    out = tmp_path / "export" / "rl_export.jsonl"
    assert write_rl_export(bench, out) == out
    rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()]
    assert [r["image"] for r in rows] == [
        "beyond/bbb/image.png",
        "easy/aaa/image.png",
        "frontier/ccc/image.png",
        "frontier/ccc/twin/image.png",
    ]
    assert [r["answer"] for r in rows] == [["F1"], [], ["F2", "F5"], ["F2"]]
    for row, task_id in zip(rows, ["bbb", "aaa", "ccc", "ttt"], strict=True):
        assert set(row) == {"answer", "image", "prompt"}
        assert row["prompt"] == f"{SYSTEM_PROMPT}\n\nquestion {task_id}?"
    assert str(tmp_path) not in out.read_text()


def test_output_is_byte_identical_and_compact(bench):
    out = bench / "rl_export.jsonl"
    first = write_rl_export(bench, out).read_bytes()
    assert write_rl_export(bench, out).read_bytes() == first
    assert first.endswith(b"\n") and b"\r" not in first
    for line in first.decode().splitlines():
        assert line == json.dumps(json.loads(line), sort_keys=True)


def test_missing_image_names_the_path(bench, tmp_path):
    image = bench / "frontier" / "ccc" / "twin" / "image.png"
    image.unlink()
    with pytest.raises(FileNotFoundError, match="twin/image.png"):
        write_rl_export(bench, tmp_path / "out.jsonl")
    assert not (tmp_path / "out.jsonl").exists()


def test_empty_benchmark_gives_an_empty_file(tmp_path):
    (tmp_path / "bench").mkdir()
    assert write_rl_export(tmp_path / "bench", tmp_path / "out.jsonl").read_bytes() == b""
