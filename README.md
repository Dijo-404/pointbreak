# Pointbreak

Find the exact point where each AI model breaks.

Innodata AI Hackathon 2026, Track 2 (Visual Task Factory). Submissions close 6 Dec 2026, 11:59 PM IST.

> Status: scaffold. Contracts and stubs only, no results yet. Every number in this README will come from a file in `reports/` or `runs/`.
> Want to help? Read [CONTRIBUTING.md](CONTRIBUTING.md) and claim an open issue.

## Problem statement

Most visual benchmarks set difficulty by hand and report one accuracy number. That number depends on dial settings the authors picked, so it says little about where capability ends. Pointbreak replaces hand-tuned dials with a search. It generates pipe-network tasks with code-computed answers, queries each model at adaptively chosen difficulty settings, fits P(correct) against the dials and reports the 50% frontier with a 95% confidence interval.

## How the pipeline works

Six components in a line with one loop: generator, harness, frontier search, benchmark emitter, validators and report. The search sends new difficulty settings back to the generator until each model's 50% point is pinned down. The full design is in [docs/technical.md](docs/technical.md) and the data formats are in [docs/contracts.md](docs/contracts.md).

## How the tasks were made hard and why the models failed

Pending. Filled from `reports/` after the search runs.

## Pilot results

Pending.

## Key findings

Pending.

## Hand check

Pending.

## Evaluation settings

Fixed in [config.yaml](config.yaml) and hashed into every response-cache key: temperature 0, 600 max tokens, images sent as base64 PNG at 1024 px on the long side, prompt version `v1`.

## Run in Docker

```bash
docker build -t pointbreak .
docker run --rm pointbreak
```

The container replays every model call from `cache/responses.db`, so no API key is needed.

## Reused components

networkx, numpy, scipy, statsmodels, pillow, opencv-python-headless, matplotlib, pytesseract, httpx, typer, pydantic, pandas, pyarrow, pyyaml, pytest.

## Manual interventions

Pending.

## Limitations

Pending.

## Team contribution

Pending.
