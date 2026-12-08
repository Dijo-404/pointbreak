# MCP server

`pointbreak-mcp` exposes the benchmark to any MCP client (Claude Desktop, Claude Code, Cursor) over stdio. An agent can read what Pointbreak is, fetch benchmark tasks, generate new tasks at chosen dial values and get answers scored by the same graph-reachability code the harness uses.

## Install

```sh
uv sync --extra mcp
```

`mcp` is not in the dev group, so the Docker image stays without it. The client tests in `tests/test_mcp.py` skip unless you run `uv sync --extra mcp` before `uv run pytest`.

The server reads the config named by `POINTBREAK_CONFIG` (default `config.yaml`), `benchmark/v1`, `benchmark/v1-extra`, `benchmark/v1.1`, `reports/` and `runs/` from the repo root, so start it from there (`uv --directory` does this).

## Client config

Claude Desktop (`claude_desktop_config.json`) or Cursor (`.cursor/mcp.json`):

```json
{
  "mcpServers": {
    "pointbreak": {
      "command": "uv",
      "args": ["--directory", "/path/to/pointbreak", "run", "--extra", "mcp", "pointbreak-mcp"]
    }
  }
}
```

Claude Code:

```sh
claude mcp add pointbreak -- uv --directory /path/to/pointbreak run --extra mcp pointbreak-mcp
```

Circuit family: add `"env": {"POINTBREAK_CONFIG": "config.circuit.yaml"}` to the same entry.

## Tools

| Tool | Does |
| --- | --- |
| `info()` | What Pointbreak is, the system prompt, the dials in order, tier counts and the answer format |
| `list_tasks(tier=None, benchmark="v1")` | Benchmark task ids with tier and dial values, never answers. Tiers: `easy`, `frontier`, `beyond`, `twin`. `benchmark` is `v1`, `v1-extra` or `v1.1` |
| `get_task(task_id, benchmark="v1")` | Task image (PNG) and question. Only ids listed in that benchmark's `manifest.json` are accepted |
| `make_task(x, index=0, seed=None)` | New task from `x`, one value in [0, 1] per dial. Returns image, question and a `handle`. A missing or NaN value is rejected |
| `score(answer, handle=None, task_id=None, benchmark=None)` | Scores a reply ending in `ANSWER: F1, F2` or `ANSWER: NONE`. Pass exactly one of `handle` or `task_id` |
| `results_summary()` | Published pointbreaks (main run and every other run under `runs/`), pilot, ablation and Brier scores |

Resources: `pointbreak://manifest` (`benchmark/v1/manifest.json`) and `pointbreak://results` (same as `results_summary`).

## What each score reveals

- `score(..., handle=...)` for a `make_task` handle returns the reference answer, the Jaccard overlap and the parsed reply.
- `score(..., task_id=...)` for a benchmark task returns only `correct`, `parsed` and `parse_fail`. The reference never leaves the server for benchmark ids.
- `benchmark` on `score` is optional. Without it the server uses the first of `v1`, `v1-extra`, `v1.1` that holds the id. The 60 ids shared by `v1` and `v1.1` have identical records, so the choice does not change the grade.

`list_tasks` and `get_task` never include an answer. Generated tasks are held in memory, up to 256 at a time, and the oldest handle expires first.

## Circuit family

`POINTBREAK_CONFIG=config.circuit.yaml` switches `info` and `make_task` to the circuit family. The benchmark tools (`list_tasks`, `get_task`, `score` by id) still read the pipe-network benchmark folders. `results_summary` reads `runs/circuit` and `reports/pilot.circuit.json`, and returns an error naming the missing file until a circuit search and fit exist.

## Example

```text
make_task(x=[0.4, 0.3, 0.2], seed=11)
  -> image, {"handle": "9f2c...", "task_id": "...", "params": {"n_pipes": 37, ...}, "question": "Water enters at SOURCE. ..."}
score(answer="Reasoning ... ANSWER: F2, F3, F4, F5, F6", handle="9f2c...")
  -> {"correct": true, "jaccard": 1.0, "parsed": ["F2", "F3", "F4", "F5", "F6"], "parse_fail": false, "reference": ["F2", "F3", "F4", "F5", "F6"]}
score(answer="ANSWER: NONE", task_id="<benchmark id>")
  -> {"correct": false, "parsed": [], "parse_fail": false}
```
