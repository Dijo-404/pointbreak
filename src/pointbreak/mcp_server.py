import functools
import json
import math
import os
import secrets
import threading
from collections import OrderedDict
from pathlib import Path

from PIL import Image

from .build import build_task
from .config import load_config
from .emit.write import MANIFEST, TIERS
from .families import load_family
from .families.base import Task
from .harness.image import prepare
from .harness.parse import parse
from .harness.parse import score as grade
from .rejections import muted

BENCHMARKS = {
    "v1": Path("benchmark") / "v1",
    "v1-extra": Path("benchmark") / "v1-extra",
    "v1.1": Path("benchmark") / "v1.1",
}
RUNS = Path("runs")
REPORTS = Path("reports")
CAP = 256
ABOUT = {
    "pipenet": (
        "Pointbreak finds the point where a vision model breaks. Each task is a pipe network "
        "image and the question is which fixtures receive water from SOURCE. Answers are computed "
        "by graph reachability in code. Three dials in [0, 1] set the difficulty, and the reported "
        "pointbreak is the dial value where a model's accuracy crosses 50%."
    ),
    "circuit": (
        "Pointbreak finds the point where a vision model breaks. Each task is a circuit diagram "
        "of lamps, switches and a battery, and the question is which lamps light. Answers are "
        "computed by graph reachability in code. Three dials in [0, 1] set the difficulty, and the "
        "reported pointbreak is the dial value where a model's accuracy crosses 50%."
    ),
}

store: OrderedDict[str, Task] = OrderedDict()
lock = threading.Lock()
ERRORS = (ValueError, OSError, KeyError, RuntimeError, ImportError)


@functools.cache
def cfg():
    return load_config(os.environ.get("POINTBREAK_CONFIG", "config.yaml"))


@functools.cache
def family():
    return load_family(cfg())


def bench(benchmark: str) -> Path:
    if benchmark not in BENCHMARKS:
        raise ValueError(f"benchmark must be one of {list(BENCHMARKS)}")
    return BENCHMARKS[benchmark]


@functools.cache
def catalog(benchmark: str = "v1") -> dict[str, tuple[str, Path]]:
    root = bench(benchmark)
    found = {}
    for rel in json.loads((root / MANIFEST).read_text())["files"]:
        if rel.endswith("/task.json"):
            parts = rel.split("/")
            tier = "twin" if parts[-2] == "twin" else parts[0]
            found[json.loads((root / rel).read_text())["task_id"]] = (tier, (root / rel).parent)
    return found


def info() -> dict:
    tiers = [t for t, _ in catalog().values()]
    return {
        "about": ABOUT.get(cfg().family, ABOUT["pipenet"]),
        "system_prompt": family().system_prompt,
        "dials": [
            {"name": n, "low": s.low, "high": s.high, "kind": s.kind}
            for n, s in cfg().params.items()
        ],
        "tiers": {t: tiers.count(t) for t in [*TIERS, "twin"]},
        "global_seed": cfg().global_seed,
        "answer_format": "End the reply with `ANSWER: F2, F5` or `ANSWER: NONE`.",
    }


def list_tasks(tier: str | None = None, benchmark: str = "v1") -> list[dict]:
    if tier is not None and tier not in [*TIERS, "twin"]:
        raise ValueError(f"tier must be one of {[*TIERS, 'twin']}")
    rows = []
    for task_id, (t, folder) in sorted(catalog(benchmark).items()):
        if tier in (None, t):
            params = json.loads((folder / "task.json").read_text())["params"]
            rows.append({"task_id": task_id, "tier": t, "params": params})
    return rows


def lookup(task_id: str, benchmark: str | None = None) -> tuple[str, Path]:
    # ids shared by v1 and v1.1 have identical records, so the first benchmark that holds one wins
    for name in [benchmark] if benchmark else BENCHMARKS:
        found = catalog(name)
        if task_id in found:
            return found[task_id]
    raise ValueError(f"unknown task_id: {task_id!r}")


def get_task(task_id: str, benchmark: str = "v1") -> tuple[bytes, dict]:
    tier, folder = lookup(task_id, benchmark)
    record = json.loads((folder / "task.json").read_text())
    with Image.open(folder / "image.png") as image:
        png = prepare(image, cfg().settings.image_long_side)
    return png, {
        "task_id": task_id,
        "tier": tier,
        "params": record["params"],
        "question": record["question"],
    }


def make_task(x: list[float | None], index: int = 0, seed: int | None = None) -> tuple[bytes, dict]:
    dials = list(cfg().params)
    # NaN travels as null, so None is accepted here and rejected with the same message
    if len(x) != len(dials) or not all(
        v is not None and math.isfinite(v) and 0 <= v <= 1 for v in x
    ):
        raise ValueError(f"x needs {len(dials)} values in [0, 1], one per dial: {dials}")
    if index < 0:
        raise ValueError("index must be >= 0")
    seed = cfg().global_seed if seed is None else seed
    handle = secrets.token_hex(8)
    # generated tasks must not append to the published reports/rejections.jsonl
    # shortcut: lock held for the whole build, so builds are serial; use a ContextVar to parallelize
    with lock, muted():
        task = build_task(family(), tuple(float(v) for v in x), index, seed)
        store[handle] = task
        while len(store) > CAP:
            store.popitem(last=False)
    png = prepare(task.image, cfg().settings.image_long_side)
    return png, {
        "handle": handle,
        "task_id": task.task_id,
        "params": task.params,
        "question": task.question,
    }


def score(
    answer: str,
    handle: str | None = None,
    task_id: str | None = None,
    benchmark: str | None = None,
) -> dict:
    if (handle is None) == (task_id is None):
        raise ValueError("pass exactly one of handle or task_id")
    if handle is not None:
        with lock:
            task = store.get(handle)
        if task is None:
            raise ValueError("unknown or expired handle")
        reference = family().answer(task.scene, task.question)
    else:
        record = json.loads((lookup(task_id, benchmark)[1] / "task.json").read_text())
        reference = family().answer(record["scene"], record["question"])
        if reference != record["answer"]:
            raise RuntimeError(f"stored answer disagrees with reachability for {task_id}")
    parsed = parse(answer)
    correct, jaccard = grade(parsed, reference)
    if handle is None:  # reference stays hidden; correct is still an exact-match oracle
        return {"correct": correct, "parsed": parsed, "parse_fail": parsed is None}
    return {
        "correct": correct,
        "jaccard": jaccard,
        "parsed": parsed,
        "parse_fail": parsed is None,
        "reference": reference,
    }


def _points(folder: Path) -> list[dict]:
    keep = ("dial", "at", "natural", "natural_ci95", "status")
    fits = json.loads((folder / "fits.json").read_text())
    return [{k: pb[k] for k in keep} for pb in fits["pointbreaks"]]


def results() -> dict:
    main = cfg().run_name()
    pointbreaks = {alias: _points(RUNS / main / alias) for alias in cfg().vision_models()}
    runs = {}
    for folder in sorted(RUNS.iterdir()) if RUNS.is_dir() else []:
        if folder.name == main or not folder.is_dir():
            continue
        found = {
            fits.parent.name: _points(fits.parent) for fits in sorted(folder.glob("*/fits.json"))
        }
        if found:
            runs[folder.name] = found
    calibration = json.loads((REPORTS / "calibration.json").read_text())
    return {
        "pointbreaks": pointbreaks,
        "runs": runs,
        "pilot": json.loads(cfg().pilot_report().read_text()),
        "ablation": json.loads((REPORTS / "ablation.json").read_text()),
        "brier": {alias: c["brier"] for alias, c in calibration.items()},
    }


def server():
    from mcp.server.mcpserver import Image as Picture
    from mcp.server.mcpserver import MCPServer
    from mcp.server.mcpserver.exceptions import ResourceError, ToolError

    app = MCPServer("pointbreak", instructions=ABOUT.get(cfg().family, ABOUT["pipenet"]))

    def show(png: bytes, meta: dict) -> list:
        return [Picture(data=png, format="png"), json.dumps(meta)]

    def get_tool(task_id: str, benchmark: str = "v1"):
        return show(*get_task(task_id, benchmark))

    def make_tool(x: list[float | None], index: int = 0, seed: int | None = None):
        return show(*make_task(x, index, seed))

    def safe(fn):
        @functools.wraps(fn)
        def run(*args, **kwargs):
            try:
                return fn(*args, **kwargs)
            except ERRORS as exc:
                raise ToolError(f"{type(exc).__name__}: {exc}") from exc

        return run

    tools = {
        "info": (info, "Describe Pointbreak, its dials, tiers and answer format."),
        "list_tasks": (list_tasks, "List benchmark task ids with tier and dials, never answers."),
        "get_task": (get_tool, "Return a benchmark task image and its question."),
        "make_task": (make_tool, "Generate a fresh task from dial values x in [0, 1] and a seed."),
        "score": (
            score,
            "Score an answer for a make_task handle (reveals the reference) or a benchmark "
            "task id (returns correct and parsed only).",
        ),
        "results_summary": (results, "Return published pointbreaks and supporting results."),
    }
    for name, (fn, text) in tools.items():
        app.tool(name=name, description=text)(safe(fn))

    @app.resource("pointbreak://manifest", mime_type="application/json")
    def manifest() -> str:
        try:
            return (BENCHMARKS["v1"] / MANIFEST).read_text()
        except ERRORS as exc:
            raise ResourceError(f"{type(exc).__name__}: {exc}") from exc

    @app.resource("pointbreak://results", mime_type="application/json")
    def results_resource() -> str:
        try:
            return json.dumps(results(), indent=2)
        except ERRORS as exc:
            raise ResourceError(f"{type(exc).__name__}: {exc}") from exc

    return app


def main() -> None:
    try:
        app = server()
    except ModuleNotFoundError as exc:
        raise SystemExit(f"{exc}. Install with: uv sync --extra mcp") from exc
    app.run()
