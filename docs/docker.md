# Docker replay

Replays every model call from `cache/responses.db`, so no API key is needed.

```bash
docker build -t pointbreak .
docker run --rm pointbreak
```

`docker run` runs `make all` with `POINTBREAK_MODE=replay`: rebuild check, pilot, search, fit, emit, validators, mutation tests, attribution, summaries, ablation, phrasing, metrics, the test suite and the report.

Timing on the development machine (x86_64, 22 cores): build 107 s from a cold cache, run 406 s, exit code 0. These numbers are from one run on 5 Dec 2026. A second person has not repeated them on a clean machine.

Notes:

- The image installs `libfribidi0`. Without it Pillow draws labels with a different text layout, the images differ, and replay fails with `CacheMiss` (see `docs/decisions.md`).
- The image has no `tesseract`, so the OCR legibility check is skipped, as it was when the benchmark was emitted.
- The code arm runs in the separate `pointbreak-sandbox:v1` image, built with `make sandbox`. Replay reads that arm from the cache and does not start it.
- The container writes its results inside itself. Copy them out with `docker run --name pb pointbreak` followed by `docker cp pb:/app/reports .`.
