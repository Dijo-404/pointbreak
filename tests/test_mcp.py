import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from pointbreak import mcp_server as srv
from pointbreak import rejections

ROOT = Path(__file__).resolve().parents[1]


def task_json(task_id: str) -> dict:
    return json.loads((srv.lookup(task_id)[1] / "task.json").read_text())


def stored(task_id: str) -> list[str]:
    return task_json(task_id)["answer"]


def reply(answer: list[str]) -> str:
    return "ANSWER: " + (", ".join(answer) or "NONE")


def test_info_lists_dials_and_tiers():
    out = srv.info()
    assert [d["name"] for d in out["dials"]] == ["n_pipes", "crossing_rate", "degradation"]
    assert out["tiers"] == {"easy": 20, "frontier": 20, "beyond": 20, "twin": 20}


def test_list_tasks_hides_answers():
    rows = srv.list_tasks("frontier")
    assert len(rows) == 20 and {r["tier"] for r in rows} == {"frontier"}
    assert all(set(r) == {"task_id", "tier", "params"} for r in rows)
    with pytest.raises(ValueError):
        srv.list_tasks("../easy")


def test_get_task_hides_answer_and_scores():
    task_id = srv.list_tasks("beyond")[0]["task_id"]
    png, meta = srv.get_task(task_id)
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert set(meta) == {"task_id", "tier", "params", "question"}
    answer = stored(task_id)
    assert srv.score(reply(answer), task_id=task_id)["correct"]
    wrong = srv.score("ANSWER: F99", task_id=task_id)
    assert not wrong["correct"]
    assert srv.score("no answer line", task_id=task_id)["parse_fail"]


def test_benchmark_scores_hide_the_reference():
    task_id = srv.list_tasks("beyond")[0]["task_id"]
    for reply_text in (reply(stored(task_id)), "ANSWER: NONE", "no answer line"):
        assert set(srv.score(reply_text, task_id=task_id)) == {"correct", "parsed", "parse_fail"}


def test_v11_and_extra_ids_score_without_naming_the_benchmark():
    assert len(srv.list_tasks(benchmark="v1.1")) == 80
    twin = srv.list_tasks("twin", "v1.1")[0]["task_id"]
    # pressure questions need the hydraulics extra, so score a leak question
    ids = [t["task_id"] for t in srv.list_tasks(benchmark="v1-extra")]
    extra = next(i for i in ids if task_json(i)["question_type"] == "leak")
    for task_id in (twin, extra):
        assert srv.score(reply(stored(task_id)), task_id=task_id)["correct"]
    assert srv.score(reply(stored(twin)), task_id=twin, benchmark="v1.1")["correct"]
    with pytest.raises(ValueError):
        srv.score("ANSWER: NONE", task_id=twin, benchmark="v1")
    with pytest.raises(ValueError, match="benchmark must be one of"):
        srv.list_tasks(benchmark="v9")


@pytest.mark.parametrize("bad", ["../manifest", "easy/x", "", "0" * 16])
def test_unknown_task_ids_rejected(bad):
    with pytest.raises(ValueError):
        srv.get_task(bad)
    with pytest.raises(ValueError):
        srv.score("ANSWER: NONE", task_id=bad)


@pytest.mark.parametrize("x", [[0.5, 0.5], [0.5, 0.5, 1.5], [0.5, -0.1, 0.5], [float("nan")] * 3])
def test_make_task_validates_dials(x):
    with pytest.raises(ValueError):
        srv.make_task(x)


def test_make_task_scores_by_handle_and_keeps_reports_clean(monkeypatch, tmp_path):
    log = tmp_path / "rejections.jsonl"
    monkeypatch.setattr(rejections, "LOG", log)
    monkeypatch.setattr(srv, "CAP", 2)
    png, meta = srv.make_task([0.2, 0.3, 0.1], index=1, seed=7)
    assert set(meta) == {"handle", "task_id", "params", "question"}
    task = srv.store[meta["handle"]]
    scored = srv.score(reply(task.answer), handle=meta["handle"])
    assert scored["correct"] and scored["reference"] == task.answer
    srv.make_task([0.2, 0.3, 0.1], index=2, seed=7)
    srv.make_task([0.2, 0.3, 0.1], index=3, seed=7)
    assert len(srv.store) == 2
    with pytest.raises(ValueError):
        srv.score("ANSWER: NONE", handle=meta["handle"])
    with pytest.raises(ValueError):
        srv.score("ANSWER: NONE")
    assert not log.exists()


def test_score_rejects_drifted_stored_answer(monkeypatch):
    task_id = srv.list_tasks("easy")[0]["task_id"]
    monkeypatch.setattr(srv, "family", lambda: SimpleNamespace(answer=lambda *_: ["F999"]))
    with pytest.raises(RuntimeError, match="disagrees"):
        srv.score("ANSWER: NONE", task_id=task_id)


def test_results_summary():
    out = srv.results()
    assert set(out["pointbreaks"]) == {"haiku", "luna"}
    assert {"gemini", "gemma", "qwen"} <= set(out["runs"]["extra"])
    assert "main" not in out["runs"]
    keys = {"dial", "at", "natural", "natural_ci95", "status"}
    points = [
        pb
        for group in (out["pointbreaks"], *out["runs"].values())
        for pbs in group.values()
        for pb in pbs
    ]
    assert points and all(set(pb) == keys for pb in points)


@pytest.fixture
def circuit_env(monkeypatch):
    monkeypatch.setenv("POINTBREAK_CONFIG", str(ROOT / "config.circuit.yaml"))
    srv.cfg.cache_clear()
    srv.family.cache_clear()
    yield
    srv.cfg.cache_clear()
    srv.family.cache_clear()


def test_config_env_serves_the_circuit_family(circuit_env):
    assert srv.family().name == "circuit"
    assert "circuit" in srv.info()["about"]
    png, meta = srv.make_task([0.2, 0.3, 0.1], index=1, seed=7)
    task = srv.store[meta["handle"]]
    assert task.task_id and png[:8] == b"\x89PNG\r\n\x1a\n"
    assert srv.score(reply(task.answer), handle=meta["handle"])["correct"]


def test_import_skips_mcp():
    code = "import sys, pointbreak.mcp_server; assert 'mcp' not in sys.modules"
    subprocess.run([sys.executable, "-c", code], check=True)


def test_missing_fits_is_a_readable_error(monkeypatch, tmp_path):
    pytest.importorskip("mcp")
    import anyio
    from mcp import Client

    monkeypatch.setattr(srv, "RUNS", tmp_path)

    async def run():
        async with Client(srv.server()) as client:
            got = await client.call_tool("results_summary", {})
            assert got.is_error and "fits.json" in got.content[0].text
            with pytest.raises(Exception, match="fits.json"):
                await client.read_resource("pointbreak://results")

    anyio.run(run)


def test_missing_manifest_is_a_readable_error(monkeypatch, tmp_path):
    pytest.importorskip("mcp")
    import anyio
    from mcp import Client

    monkeypatch.setitem(srv.BENCHMARKS, "v1", tmp_path)

    async def run():
        async with Client(srv.server()) as client:
            with pytest.raises(Exception, match="manifest.json"):
                await client.read_resource("pointbreak://manifest")

    anyio.run(run)


def test_client_round_trip():
    pytest.importorskip("mcp")
    import anyio
    from mcp import Client

    async def run():
        async with Client(srv.server()) as client:
            names = {t.name for t in (await client.list_tools()).tools}
            assert names == {
                "info",
                "list_tasks",
                "get_task",
                "make_task",
                "score",
                "results_summary",
            }
            task_id = srv.list_tasks("easy")[0]["task_id"]
            got = await client.call_tool("get_task", {"task_id": task_id})
            assert [c.type for c in got.content] == ["image", "text"]
            assert set(json.loads(got.content[1].text)) == {"task_id", "tier", "params", "question"}
            scored = await client.call_tool(
                "score", {"answer": reply(stored(task_id)), "task_id": task_id}
            )
            assert json.loads(scored.content[0].text)["correct"]
            bad = await client.call_tool("make_task", {"x": [2, 0, 0]})
            assert bad.is_error and "[0, 1]" in bad.content[0].text
            nan = await client.call_tool("make_task", {"x": [None, 0.3, 0.1]})
            assert nan.is_error and "[0, 1]" in nan.content[0].text
            assert "validation error" not in nan.content[0].text
            manifest = await client.read_resource("pointbreak://manifest")
            assert "files" in json.loads(manifest.contents[0].text)

    anyio.run(run)


def test_server_starts_without_reading_benchmark(monkeypatch):
    pytest.importorskip("mcp")

    def unreadable():
        raise FileNotFoundError("benchmark/v1/manifest.json")

    monkeypatch.setattr(srv, "info", unreadable)
    assert srv.server() is not None
