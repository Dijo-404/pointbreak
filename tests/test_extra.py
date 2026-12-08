import json
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("wntr")

from pointbreak import io  # noqa: E402
from pointbreak.config import load_config  # noqa: E402
from pointbreak.emit import extra  # noqa: E402
from pointbreak.emit.load import load_benchmark  # noqa: E402
from pointbreak.families import load_family  # noqa: E402
from pointbreak.families.pipenet import leak, pressure  # noqa: E402

BENCH = Path("benchmark/v1-extra")
cfg = load_config()
manifest = json.loads((BENCH / "manifest.json").read_text())
folders = sorted(p.parent for p in BENCH.glob("*/*/task.json"))


def record(folder: Path) -> dict:
    return json.loads((folder / "task.json").read_text())


def of_kind(kind: str) -> list[Path]:
    return [f for f in folders if record(f)["question_type"] == kind]


def test_manifest_states_the_tier_proxy_and_counts():
    assert manifest["tier_basis"] == "proxy: luna reachability fit"
    assert manifest["checks"]["ok"]
    for kind in extra.FIRST_INDEX:
        assert len(of_kind(kind)) == sum(extra.PER_TIER.values())
        tiers = [record(f)["tier"] for f in of_kind(kind)]
        assert {t: tiers.count(t) for t in extra.PER_TIER} == extra.PER_TIER


def test_benchmark_loads_and_answers_recompute():
    tasks = load_benchmark(BENCH, load_family(cfg))
    assert len(tasks) == len(folders)
    assert all(t.answer for t in tasks)


@pytest.mark.parametrize("kind", ["leak", "pressure"])
def test_rebuild_from_seed_is_byte_identical(kind):
    for folder in of_kind(kind)[:2]:
        rec = record(folder)
        task = extra.rebuild(cfg, rec, manifest["global_seed"])
        assert io.png_bytes(task.image) == (folder / "image.png").read_bytes()
        assert task.answer == rec["answer"] and task.task_id == rec["task_id"]
        text = json.dumps(
            io.task_record(task, **{k: rec[k] for k in extra.EXTRA_KEYS}), indent=2, sort_keys=True
        )
        assert text + "\n" == (folder / "task.json").read_text()


def test_re_emit_reproduces_the_first_task_of_each_tier(tmp_path):
    counts = {"easy": 1, "frontier": 1, "beyond": 1}
    extra.run_extra(cfg, out=tmp_path, counts=counts)
    again = sorted(tmp_path.glob("*/*/task.json"))
    assert len(again) == 2 * len(counts)
    for path in again:
        stored = BENCH / path.relative_to(tmp_path).parent
        assert path.read_bytes() == (stored / "task.json").read_bytes()
        assert (path.parent / "image.png").read_bytes() == (stored / "image.png").read_bytes()


def test_emit_refuses_to_overwrite_another_benchmark():
    with pytest.raises(ValueError):
        extra.run_extra(cfg, out=Path("benchmark/v1"))


def test_leak_question_names_a_visible_fixture_pipe():
    for folder in of_kind("leak"):
        rec = record(folder)
        label = rec["question"].split("feeds ")[1].split("?")[0]
        assert label in rec["scene"]["fixtures"]
        assert leak.FEED_QUESTION.format(fixture=label) == rec["question"]
        assert all(v.startswith("V") for v in rec["answer"])


def test_pressure_answers_are_unique_and_wet():
    for folder in of_kind("pressure"):
        rec = record(folder)
        wet = pressure.wet_pressures(rec["scene"])
        low = sorted(wet.values())
        assert rec["answer"] == [min(wet, key=wet.get)]
        assert low[1] - low[0] >= extra.MIN_GAP and low[0] >= extra.MIN_PRESSURE


def test_feed_question_is_deterministic():
    scene = {
        "nodes": {n: [0, 0] for n in ("n0", "n1", "n2")},
        "edges": [["n0", "n1"], ["n1", "n2"]],
        "overpasses": [],
        "source": "n0",
        "fixtures": {"F1": "n2"},
        "valves": [{"label": "V1", "edge": ["n0", "n1"], "closed": False}],
    }
    question = leak.make_feed_question(scene, np.random.default_rng(1))
    assert question == leak.FEED_QUESTION.format(fixture="F1")
    assert leak.answer(scene, question) == ["V1"]


def test_closed_pipe_inside_a_loop_does_not_crash_pressure():
    scene = {
        "nodes": {n: [0, 0] for n in ("n0", "n1", "n2", "n3")},
        "edges": [["n0", "n1"], ["n1", "n2"], ["n0", "n3"], ["n3", "n2"]],
        "overpasses": [],
        "source": "n0",
        "fixtures": {"F1": "n1", "F2": "n2"},
        "valves": [{"label": "V1", "edge": ["n1", "n2"], "closed": True}],
    }
    assert pressure.answer(scene, pressure.QUESTION_WET)


def test_mcp_serves_the_extra_set_by_name():
    from pointbreak import mcp_server as srv

    rows = srv.list_tasks(benchmark="v1-extra")
    assert len(rows) == len(folders)
    png, meta = srv.get_task(rows[0]["task_id"], "v1-extra")
    assert png[:4] == b"\x89PNG" and "ANSWER" in meta["question"]
    assert srv.list_tasks() != rows
    with pytest.raises(ValueError):
        srv.list_tasks(benchmark="../v1")
