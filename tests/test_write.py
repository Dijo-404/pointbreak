import json
import re
import subprocess
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from pointbreak import io
from pointbreak.build import task_id
from pointbreak.config import Config, load_config
from pointbreak.emit.types import Entry
from pointbreak.emit.write import write_benchmark
from pointbreak.families import load_family
from pointbreak.families.base import Task, TaskFamily

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).parent / "fixtures"
PARAMS = {"n_pipes": 8, "crossing_rate": 0.0, "degradation": 0.0}
X = (0.1, 0.2, 0.3)


@pytest.fixture(autouse=True)
def repo_cwd(monkeypatch):
    monkeypatch.chdir(ROOT)


def make_task(cfg: Config, family: TaskFamily, index: int, flip: str | None = None) -> Task:
    scene = json.loads((FIXTURES / "scene_basic.json").read_text())
    for valve in scene["valves"]:
        if valve["label"] == flip:
            valve["closed"] = not valve["closed"]
    question = family.make_question(scene, np.random.default_rng(index))
    return Task(
        task_id=task_id(family.name, PARAMS, index, cfg.global_seed, flip),
        family=family.name,
        params=PARAMS,
        seed=1000 + index,
        scene=scene,
        question=question,
        answer=family.answer(scene, question),
        image=Image.new("RGB", (16, 16), (index * 20 % 256, 0, 0)),
    )


def make_fits(cfg: Config) -> dict[str, dict]:
    return {
        alias: {
            "model": alias,
            "coef": [0.0, 1.0, 2.0, 3.0],
            "pointbreaks": [{"dial": "n_pipes", "natural": 24.0, "status": "ok"}],
        }
        for alias in cfg.vision_models()
    }


def make_entries(cfg: Config, family: TaskFamily) -> list[Entry]:
    entries = [
        Entry(make_task(cfg, family, 0), "easy", X, 0, {"haiku": 0.9, "luna": 0.85}),
        Entry(make_task(cfg, family, 1), "easy", X, 1, {"haiku": 0.95, "luna": 0.9}),
        Entry(make_task(cfg, family, 2), "beyond", X, 2, {"haiku": 0.1, "luna": 0.05}),
    ]
    for index in (3, 4, 5):
        twin = make_task(cfg, family, index, flip="V1") if index < 5 else None
        entries.append(
            Entry(
                make_task(cfg, family, index),
                "frontier",
                X,
                index,
                {"haiku": 0.5, "luna": 0.4},
                twin=twin,
                flip="V1" if twin else None,
            )
        )
    return entries


def build_benchmark(out: Path) -> tuple[Config, TaskFamily, list[Entry], Path]:
    cfg = load_config(ROOT / "config.yaml")
    family = load_family(cfg)
    entries = make_entries(cfg, family)
    write_benchmark(cfg, entries, make_fits(cfg), out)
    return cfg, family, entries, out


def test_layout_and_twins(tmp_path):
    cfg, family, entries, out = build_benchmark(tmp_path / "bench")
    main = entries[3].task.task_id
    assert (out / "easy" / entries[0].task.task_id / "image.png").is_file()
    assert (out / "easy" / entries[1].task.task_id / "task.json").is_file()
    assert (out / "beyond" / entries[2].task.task_id / "task.json").is_file()
    assert (out / "frontier" / main / "image.png").is_file()
    assert (out / "frontier" / main / "twin" / "image.png").is_file()

    record = json.loads((out / "frontier" / main / "task.json").read_text())
    assert record["tier"] == "frontier"
    assert record["x"] == list(X)
    assert record["index"] == 3
    assert record["p_hat"] == {"haiku": 0.5, "luna": 0.4}
    assert "twin_of" not in record

    twin = json.loads((out / "frontier" / main / "twin" / "task.json").read_text())
    assert twin["twin_of"] == main
    assert twin["flip"] == "V1"
    assert twin["tier"] == "frontier"
    assert twin["task_id"] == entries[3].twin.task_id


def test_manifest_keys(tmp_path):
    cfg, _, entries, out = build_benchmark(tmp_path / "bench")
    text = (out / "manifest.json").read_text()
    manifest = json.loads(text)

    assert text.endswith("}\n")
    assert text == json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    assert set(manifest) == {
        "global_seed",
        "git_commit",
        "config_sha256",
        "python",
        "packages",
        "models",
        "files",
    }
    assert manifest["global_seed"] == cfg.global_seed
    assert manifest["config_sha256"] == io.sha256((ROOT / "config.yaml").read_bytes())
    assert set(manifest["packages"]) == {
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
    }
    assert set(manifest["models"]) == set(cfg.vision_models())
    assert manifest["models"]["haiku"]["id"] == cfg.models["haiku"].id
    assert manifest["models"]["haiku"]["coef"] == [0.0, 1.0, 2.0, 3.0]
    assert manifest["models"]["haiku"]["pointbreaks"][0]["natural"] == 24.0

    files = manifest["files"]
    assert "manifest.json" not in files
    main = entries[3].task.task_id
    assert files[f"frontier/{main}/twin/image.png"] == io.sha256(
        (out / "frontier" / main / "twin" / "image.png").read_bytes()
    )
    assert len(files) == len([p for p in out.rglob("*") if p.is_file()]) - 1


def test_git_commit_falls_back_to_unknown_with_warning(tmp_path, monkeypatch):
    def fail(*args, **kwargs):
        raise OSError("no git")

    monkeypatch.delenv("GIT_COMMIT", raising=False)
    monkeypatch.setattr(subprocess, "run", fail)
    with pytest.warns(UserWarning, match="GIT_COMMIT"):
        _, _, _, out = build_benchmark(tmp_path / "bench")
    assert json.loads((out / "manifest.json").read_text())["git_commit"] == "unknown"


def test_git_commit_env_wins(tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_COMMIT", "abc123")
    _, _, _, out = build_benchmark(tmp_path / "bench")
    assert json.loads((out / "manifest.json").read_text())["git_commit"] == "abc123"


def test_two_writes_are_identical(tmp_path):
    _, _, _, first = build_benchmark(tmp_path / "a")
    _, _, _, second = build_benchmark(tmp_path / "b")
    names = sorted(p.relative_to(first) for p in first.rglob("*") if p.is_file())
    assert names == sorted(p.relative_to(second) for p in second.rglob("*") if p.is_file())
    for name in names:
        assert (first / name).read_bytes() == (second / name).read_bytes()


def test_no_timestamps_or_absolute_paths(tmp_path):
    _, _, _, out = build_benchmark(tmp_path / "bench")
    for path in out.rglob("*.json"):
        text = path.read_text()
        for absolute in (tmp_path, ROOT, Path.home()):
            assert str(absolute) not in text
        assert not re.search(r"\d{4}-\d{2}-\d{2}T\d{2}:", text)
