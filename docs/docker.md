# Docker replay

Replays every model call from `cache/responses.db`, so no API key is needed.

```bash
docker build -t pointbreak .
docker run --rm --network none pointbreak
```

`docker run` runs `make all` with `POINTBREAK_MODE=replay`: rebuild check, pilot, search, fit, emit, validators, mutation tests, attribution, summaries, ablation, phrasing, truncation, sweeps, interaction, envelope, the v1.1 verify, metrics, forms, compare, the test suite and the report. `emit-extra`, `ocr` and the shared-holdout script are not run.

The manifest's `git_commit` comes from the `GIT_COMMIT` build argument: `docker build --build-arg GIT_COMMIT=$(git rev-parse HEAD) .`. Without it the image writes `unknown` and warns.

Checked on 5 Dec 2026 (before the 8 Dec changes, so not re-run for them) from a fresh `git clone` of the pushed repository (commit `c1bd602`), with `docker run --rm --network none pointbreak`: build 120 s, run 428 s, exit code 0. The development machine is x86_64 with 22 cores. It was repeated at commit `cf93f22` (after the stretch modules and the `laya` extra were added to `uv.lock`): build 154 s, run 421 s, exit code 0. It was repeated again at commit `cb4ed4f`, after the MCP server was added: build 162 s, run 529 s, exit code 0, with other jobs running on the machine. Every file the run wrote to `reports/` was byte-identical to the committed copy, except `test_log.txt`, which lists the newer tests (526 passed, 9 skipped). A second person has not repeated this on another machine.

Notes:

- The image installs `libfribidi0`. Without it Pillow draws labels with a different text layout, the images differ, and replay fails with `CacheMiss` (see `docs/decisions.md`).
- The image has no `tesseract`, so the OCR legibility check is skipped, as it was when the benchmark was emitted.
- The code arm runs in the separate `pointbreak-sandbox:v1` image, built with `make sandbox`. Replay reads that arm from the cache and does not start it.
- The container writes its results inside itself. Copy them out with `docker run --name pb pointbreak` followed by `docker cp pb:/app/reports .`.
