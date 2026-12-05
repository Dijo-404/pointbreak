# MCP server

`pointbreak-mcp` exposes the benchmark to any MCP client (Claude Desktop, Claude Code, Cursor) over stdio. An agent can read what Pointbreak is, fetch benchmark tasks, generate new tasks at chosen dial values and get answers scored by the same graph-reachability code the harness uses.

## Install

```sh
uv sync --extra mcp
```

`mcp` is not in the dev group, so the Docker image stays without it. The client tests in `tests/test_mcp.py` skip unless you run `uv sync --extra mcp` before `uv run pytest`.

The server reads `config.yaml`, `benchmark/v1/`, `reports/` and `runs/main/` from the repo root, so start it from there (`uv --directory` does this).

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

## Tools

| Tool | Does |
| --- | --- |
| `info()` | What Pointbreak is, the system prompt, the dials in order, tier counts and the answer format |
| `list_tasks(tier=None)` | Benchmark task ids with tier and dial values. Tiers: `easy`, `frontier`, `beyond`, `twin` |
| `get_task(task_id)` | Task image (PNG) and question. Only ids listed in `manifest.json` are accepted |
| `make_task(x, index=0, seed=None)` | New task from `x`, one value in [0, 1] per dial. Returns image, question and a `handle` |
| `score(answer, handle=None, task_id=None)` | Scores a reply ending in `ANSWER: F1, F2` or `ANSWER: NONE`. Reveals the reference answer |
| `results_summary()` | Published pointbreaks, pilot, ablation and Brier scores |

Resources: `pointbreak://manifest` (`benchmark/v1/manifest.json`) and `pointbreak://results` (same as `results_summary`).

No response contains an answer or a scene before `score` is called. Generated tasks are held in memory, up to 256 at a time, and the oldest handle expires first.

## Example

```text
make_task(x=[0.4, 0.3, 0.2], seed=11)
  -> image, {"handle": "9f2c...", "task_id": "...", "params": {"n_pipes": 37, ...}, "question": "Water enters at SOURCE. ..."}
score(answer="Reasoning ... ANSWER: F2, F3, F4, F5, F6", handle="9f2c...")
  -> {"correct": true, "jaccard": 1.0, "parsed": ["F2", "F3", "F4", "F5", "F6"], "parse_fail": false, "reference": ["F2", "F3", "F4", "F5", "F6"]}
```
