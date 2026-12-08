# Technical explanation

Pointbreak finds the difficulty setting where each model's accuracy on pipe-network images crosses 50%. Numbers cite the file they come from.

## Design decisions

- **Answers come from code.** Each task is a scene graph, and the answer is graph reachability. No model grades another model, so a wrong answer is a model error and not a grader error.
- **One seed per task.** Seed and dial settings rebuild the same image byte for byte ([reports/rebuild_check.json](../reports/rebuild_check.json): 20 of 20 match), so any task can be checked later.
- **Adaptive search over a logistic model.** Hand-picked difficulty levels hide where capability ends. We fit P(correct) against the dials and query where the fit is least certain, which uses few calls per model (168 each, [runs/main/haiku/calls.parquet](../runs/main/haiku/calls.parquet)).
- **Response cache with replay.** Every call is stored in `cache/responses.db`, so the run replays offline and costs nothing.
- **Family plugins.** The harness, search and report know nothing about pipes. A second family needs only a generator and an answer function.

## Assumptions

- **Logistic form in the unit-cube dials.** Real accuracy may not be logistic in pipe count. The calibration check guards this: Brier 0.152 (Haiku) and 0.126 (Luna) on 24 held-out calls each ([reports/calibration.json](../reports/calibration.json)).
- **A 50% threshold.** It is a convention. Other thresholds move the pointbreak.
- **Exact set-match scoring.** One wrong fixture makes the answer wrong, so large networks are scored harshly. A parse failure also counts as wrong (11 of 168 for Haiku, 28 of 168 for Luna), which can pull a frontier down.
- **Fixed prompt version `v1`.** A different prompt could shift every frontier.
- **One task per setting.** A single task per point is noisy, so the fit pools all points and reports a bootstrap interval ([runs/main/haiku/fits.json](../runs/main/haiku/fits.json)).

## Reused components

Python 3.11 with: networkx 3.6.1, numpy 2.4.6, scipy 1.17.1, statsmodels 0.15.0, pillow 13.0.0, opencv-python-headless 5.1.0.95, matplotlib 3.11.2, pytesseract 0.3.13, httpx 0.29.0, typer 0.29.3, pydantic 2.14.4, pandas 3.1.2, pyarrow 26.0.1, pyyaml 6.0.4 and pytest 9.2.0 (from [uv.lock](../uv.lock)).

Fonts: DejaVu Sans, Sans Mono and Serif 2.35, under the Bitstream Vera licence, unmodified ([assets/fonts/LICENSES.md](../assets/fonts/LICENSES.md)).

Docker: base image `python:3.11-slim` for the main image (with `make`), and for the code-arm sandbox (networkx 3.6.1 only, no network, non-root user).

## Model choices

| Alias | Model | Route | Role |
| --- | --- | --- | --- |
| haiku | `anthropic/claude-haiku-5.5` | OpenRouter | vision |
| luna | `openai/gpt-6-luna` | OpenRouter | vision |
| codex | `openai/gpt-5.3-codex` | OpenRouter | code arm |
| claude | `claude-haiku-5-5` | Anthropic API | text: failure summaries and phrasing extraction |
| gemini | `google/gemini-3.1-flash-lite` | OpenRouter | follow-up vision (`config.extra.yaml`) |
| gemma | `google/gemma-4-31b-it` | OpenRouter | follow-up vision |
| llama4 | `meta-llama/llama-4-maverick` | OpenRouter | follow-up vision, the fifth family |
| qwen | `qwen/qwen3.8-flash` | OpenRouter | follow-up vision |
| gemini25, qwenvl, mistral | `google/gemini-2.5-flash-lite`, `qwen/qwen3-vl-30b-a3b-instruct`, `mistralai/mistral-small-3.2-24b-instruct` | OpenRouter | pilot only, not searched (flat curves) |

Source: [config.yaml](../config.yaml) and [config.extra.yaml](../config.extra.yaml), which has `max_tokens` 16000. Codex goes through OpenRouter because OpenAI's chat endpoint rejects it ([docs/decisions.md](decisions.md)). Temperature is 0 and is hashed into every cache key, so repeat calls stay as close to the recorded answers as the API allows. The Anthropic request omits the field because the model rejects it, and neither OpenRouter model lists it as supported, so it may have no effect live. Luna is the tiering reference because Haiku's fitted accuracy stayed above the Beyond cutoff.

## Task variation strategy

- **Searched dials:** pipe count 8 to 80, crossing rate 0 to 0.6 and image degradation 0 to 1 ([config.yaml](../config.yaml)).
- **Unsearched variation:** layout, fixture and valve placement, label fonts (three DejaVu faces), line width and tint. These come from the seed.
- **Tiers:** Easy at predicted accuracy 0.8 or higher, Frontier at 0.35 to 0.65, Beyond at 0.2 or lower, 20 tasks each ([benchmark/v1/manifest.json](../benchmark/v1/manifest.json)).
- **Counterfactual twins:** each Frontier task has a twin that differs by one valve flip, so a model that ignores valves gets one of the pair wrong.
- **Phrasing test:** 100 crawled plumbing questions give wording patterns (extracted by Claude). 8 casual templates, written before the crawl, are used on 30 tasks (the 20 Frontier tasks plus 10 of their twins) with the same image. The gap is not significant: p 0.77 (Haiku) and 1.0 (Luna) ([reports/phrasing.json](../reports/phrasing.json)).

Result: only pipe count showed a measurable effect. The 95% intervals for the crossing and degradation coefficients include zero for both models ([runs/main/luna/fits.json](../runs/main/luna/fits.json)).

## Tools and AI declaration

- **Claude Code agents** (Anthropic Claude models) wrote and reviewed much of this repository through GitHub issues and pull requests.
- **OpenRouter** routed the Haiku, Luna and Codex calls.
- **Anthropic API** ran the `claude` text role: failure-class summaries ([reports/attribution_summaries.json](../reports/attribution_summaries.json)) and question extraction. These texts are **model-written**.
- **OpenAI API:** the backend exists, but the recorded runs did not use it. One test call showed it rejects the Codex model, so Codex is routed through OpenRouter.
- **Codex** (`gpt-5.3-codex`) writes a program per task for the code arm. The generated code runs in a sandbox with no network ([reports/ablation.json](../reports/ablation.json)).
- **Firecrawl** crawled 100 plumbing questions for the phrasing test. Claude extracted the wording patterns from them (**model-written**).
- **ElevenLabs** voices the demo narration. The script in `demo/script.md` is written by us.
- **Tesseract** is wired in as a label-legibility check but is not used: an audit flagged 77 of 80 benchmark tasks as unreadable, including ones a person reads easily, so the image leaves it out.

## Limitations

- One task family and two vision models, 168 calls each. The pointbreak intervals are 16 to 20 pipes wide and overlap between the models ([runs/main/haiku/fits.json](../runs/main/haiku/fits.json)).
- Parse failures probably come from token-limit truncation, which we did not confirm.
- The failure classifier cannot isolate crossing-as-joint ([reports/attribution.json](../reports/attribution.json)).
- Scenes above 48 pipes come from a repaired sampler and are not stable against earlier generator versions.
- The hand check and the check of the model-written summaries are not done ([reports/hand_check.md](../reports/hand_check.md)).

## Manual interventions

- Max tokens raised from 600 to 6000, because hidden reasoning tokens count toward the limit.
- Pipe range widened from 8 to 48 up to 8 to 80, because Luna's lowest predicted accuracy was 0.293 (first-run fit, commit ad3f7e9, at 48 pipes, crossing rate 0.6 and degradation 1) and the Beyond tier stayed empty ([docs/decisions.md](decisions.md)).
- Tiering reference changed from Haiku to Luna.
- Spend capped at $2 for each model in each stage ([config.yaml](../config.yaml)). Recorded spend is $0.99 (Haiku), $1.31 (Luna) and $0.71 (Codex) ([reports/metrics.json](../reports/metrics.json)); the Anthropic API returns no cost, so Claude shows $0.
- Codex routed through OpenRouter, and `temperature` dropped from Anthropic requests.
- Runs went one process at a time after the host ran out of memory twice.
- Phrasing names moved from the image into the question, because the renderer cannot place long labels in dense scenes ([docs/decisions.md](decisions.md)).
