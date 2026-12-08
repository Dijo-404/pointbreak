import functools
import json
import math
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

BENCH = Path("benchmark") / "v1"
EXTRA = Path("benchmark") / "v1-extra"
RUNS = Path("runs") / "main"
REPORTS = Path("reports")
CAP = 256
ABOUT = (
    "Pointbreak finds the point where a vision model breaks. Each task is a pipe network image "
    "and the question is which fixtures receive water from SOURCE. Answers are computed by graph "
    "reachability in code. Three dials in [0, 1] set the difficulty, and the reported pointbreak "
    "is the dial value where a model's accuracy crosses 50%."
)

store: OrderedDict[str, Task] = OrderedDict()
lock = threading.Lock()
ERRORS = (ValueError, OSError, KeyError, RuntimeError)


@functools.cache
def cfg():
    return load_config()


@functools.cache
def family():
    return load_family(cfg())


def bench(benchmark: str) -> Path:
    if benchmark not in ("v1", "v1-extra"):
        raise ValueError("benchmark must be 'v1' or 'v1-extra'")
    return BENCH if benchmark == "v1" else EXTRA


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
        "about": ABOUT,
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


def lookup(task_id: str, benchmark: str = "v1") -> tuple[str, Path]:
    if task_id not in catalog(benchmark):
        raise ValueError(f"unknown task_id: {task_id!r}")
    return catalog(benchmark)[task_id]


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


def make_task(x: list[float], index: int = 0, seed: int | None = None) -> tuple[bytes, dict]:
    dials = list(cfg().params)
    if len(x) != len(dials) or not all(math.isfinite(v) and 0 <= v <= 1 for v in x):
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


def score(answer: str, handle: str | None = None, task_id: str | None = None) -> dict:
    if (handle is None) == (task_id is None):
        raise ValueError("pass exactly one of handle or task_id")
    if handle is not None:
        with lock:
            task = store.get(handle)
        if task is None:
            raise ValueError("unknown or expired handle")
        layout, question, stored = task.scene, task.question, None
    else:
        record = json.loads((lookup(task_id)[1] / "task.json").read_text())
        layout, question, stored = record["scene"], record["question"], record["answer"]
    reference = family().answer(layout, question)
    if stored is not None and reference != stored:
        raise RuntimeError(f"stored answer disagrees with reachability for {task_id}")
    parsed = parse(answer)
    correct, jaccard = grade(parsed, reference)
    return {
        "correct": correct,
        "jaccard": jaccard,
        "parsed": parsed,
        "parse_fail": parsed is None,
        "reference": reference,
    }


def results() -> dict:
    keep = ("dial", "at", "natural", "natural_ci95", "status")
    pointbreaks = {
        alias: [
            {k: pb[k] for k in keep}
            for pb in json.loads((RUNS / alias / "fits.json").read_text())["pointbreaks"]
        ]
        for alias in cfg().vision_models()
    }
    calibration = json.loads((REPORTS / "calibration.json").read_text())
    return {
        "pointbreaks": pointbreaks,
        "pilot": json.loads((REPORTS / "pilot.json").read_text()),
        "ablation": json.loads((REPORTS / "ablation.json").read_text()),
        "brier": {alias: c["brier"] for alias, c in calibration.items()},
    }


def server():
    from mcp.server.mcpserver import Image as Picture
    from mcp.server.mcpserver import MCPServer
    from mcp.server.mcpserver.exceptions import ResourceError, ToolError

    app = MCPServer("pointbreak", instructions=ABOUT)

    def show(png: bytes, meta: dict) -> list:
        return [Picture(data=png, format="png"), json.dumps(meta)]

    def get_tool(task_id: str, benchmark: str = "v1"):
        return show(*get_task(task_id, benchmark))

    def make_tool(x: list[float], index: int = 0, seed: int | None = None):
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
        "score": (score, "Score an answer for a handle or task id and reveal the reference."),
        "results_summary": (results, "Return published pointbreaks and supporting results."),
    }
    for name, (fn, text) in tools.items():
        app.tool(name=name, description=text)(safe(fn))

    @app.resource("pointbreak://manifest", mime_type="application/json")
    def manifest() -> str:
        try:
            return (BENCH / MANIFEST).read_text()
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
