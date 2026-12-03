import json

import pytest

from pointbreak import build, io
from pointbreak.emit.load import frontier_set, load_benchmark
from test_write import ROOT, build_benchmark


@pytest.fixture(autouse=True)
def repo_cwd(monkeypatch):
    monkeypatch.chdir(ROOT)


def reseal(out):
    manifest = json.loads((out / "manifest.json").read_text())
    manifest["files"] = {
        path.relative_to(out).as_posix(): io.sha256(path.read_bytes())
        for path in sorted(out.rglob("*"))
        if path.is_file() and path.name != "manifest.json"
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


def test_clean_load_returns_every_task_with_twins(tmp_path, monkeypatch):
    cfg, family, entries, out = build_benchmark(tmp_path / "bench")

    def no_generator(*args, **kwargs):
        raise AssertionError("loader must not call the generator")

    monkeypatch.setattr(build, "build_task", no_generator)
    loaded = load_benchmark(out, family)

    expected = {e.task.task_id for e in entries} | {e.twin.task_id for e in entries if e.twin}
    assert {t.task_id for t in loaded} == expected
    assert len(loaded) == 8
    twin = next(t for t in loaded if t.task_id == entries[3].twin.task_id)
    assert twin.family == family.name
    assert twin.image.size == (16, 16)


def test_edited_image_byte_names_file(tmp_path):
    _, family, entries, out = build_benchmark(tmp_path / "bench")
    image = out / "easy" / entries[0].task.task_id / "image.png"
    data = image.read_bytes()
    image.write_bytes(data[:-1] + bytes([data[-1] ^ 1]))

    with pytest.raises(ValueError, match="image.png"):
        load_benchmark(out, family)


def test_changed_answer_names_task_id(tmp_path):
    _, family, entries, out = build_benchmark(tmp_path / "bench")
    task_id = entries[0].task.task_id
    record_path = out / "easy" / task_id / "task.json"
    record = json.loads(record_path.read_text())
    record["answer"] = ["F9"]
    record_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    reseal(out)

    with pytest.raises(ValueError, match=task_id):
        load_benchmark(out, family)


def test_frontier_set_orders_frontier_then_twins(tmp_path):
    _, family, entries, out = build_benchmark(tmp_path / "bench")
    mains = sorted(e.task.task_id for e in entries if e.tier == "frontier")
    twin_owners = sorted(e.task.task_id for e in entries if e.twin is not None)
    first_twin = next(e.twin.task_id for e in entries if e.task.task_id == twin_owners[0])

    result = frontier_set(out, family, 4)

    assert [t.task_id for t in result[:3]] == mains
    assert result[3].task_id == first_twin
    assert result[3].task_id not in mains


def test_frontier_set_raises_when_too_large(tmp_path):
    _, family, _, out = build_benchmark(tmp_path / "bench")

    with pytest.raises(ValueError):
        frontier_set(out, family, 6)
