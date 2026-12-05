<img src="docs/logo.svg" alt="Pointbreak logo" width="56" height="56">

# Pointbreak

Find the exact point where each AI model breaks.

Innodata AI Hackathon 2026, Track 2 (Visual Task Factory). Submissions close 6 Dec 2026, 11:55 PM IST.

Every number below comes from a file in `reports/`, `runs/` or `benchmark/`. Want to help? Read [CONTRIBUTING.md](CONTRIBUTING.md) and claim an open issue. The web app is live at https://pointbreak-five.vercel.app (source: [web/](web)). Visitors can read the results and browse the benchmark without an account. With an account, a user adds an OpenRouter key, runs the quick (12 tasks) or full (80 tasks) benchmark on their own model, reviews every task, and exports a research report as Markdown or HTML ([web/README.md](web/README.md)). The old static page is kept in [site/index.html](site/index.html).

Any MCP client (Claude Desktop, Claude Code, Cursor) can fetch tasks, generate new ones and score answers through the `pointbreak-mcp` server: see [docs/mcp.md](docs/mcp.md).

## Problem statement

Most visual benchmarks set difficulty by hand and report one accuracy number. That number depends on dial settings the authors picked, so it says little about where capability ends. Pointbreak replaces hand-tuned dials with a search. It generates pipe-network tasks with code-computed answers, queries each model at adaptively chosen difficulty settings, fits P(correct) against the dials and reports the 50% frontier with a 95% confidence interval.

## How the pipeline works

Six components in a line with one loop: generator, harness, frontier search, benchmark emitter, validators and report. The search sends new difficulty settings back to the generator until each model's 50% point is pinned down. The full design is in [docs/technical.md](docs/technical.md) and the data formats are in [docs/contracts.md](docs/contracts.md).

## How the tasks were made hard and why the models failed

Each task is a pipe network with a source, fixtures, valves and overpasses. The question is which fixtures receive water. Three dials set the difficulty: pipe count (8 to 80), crossing rate (0 to 0.6, overpasses per pipe: a scene gets up to `round(crossing_rate * n_pipes)` overpasses, pipes that cross without joining) and image degradation (0 to 1). The answer is computed by graph reachability in code, so no model decides what is correct. Above 48 pipes, plain random scenes were mostly trivial, so the sampler repairs valves until the answer depends on the overpasses and between 20% and 80% of fixtures are reached.

Failures were sorted into exclusive classes by comparing each wrong answer with the answers a specific misreading would give ([reports/attribution.json](reports/attribution.json)):

<!-- table:attribution -->
| Model | Class | Count |
| --- | --- | --- |
| haiku | crossing_as_joint | 0 |
| haiku | label_error | 15 |
| haiku | other | 35 |
| haiku | valve_ignored | 0 |
| haiku | valve_misread | 13 |
| luna | crossing_as_joint | 0 |
| luna | label_error | 14 |
| luna | other | 39 |
| luna | valve_ignored | 0 |
| luna | valve_misread | 6 |
<!-- /table:attribution -->

"other" is the largest class for both models: those wrong answers match none of the single-misreading hypotheses. A second, non-exclusive block records which failures are consistent with a given misreading. For Luna, 5 failures are consistent with reading a crossing as a joint and Haiku has none. The classifier cannot isolate that failure ([#92](https://github.com/Dijo-404/pointbreak/issues/92)), so treat the crossing-as-joint count as a lower bound on what the data allows, not as a measurement of how often it happens.

The one-paragraph descriptions of each failure class in [reports/attribution_summaries.json](reports/attribution_summaries.json) are **model-written** (Claude, from the failed responses). A person must check 10 of them against the images using [reports/summary_check.md](reports/summary_check.md); that check is not done yet.

## Pilot results

Before the search, each model was tried at the easy corner and the hard corner of the dial space, 5 tasks per corner ([reports/pilot.json](reports/pilot.json)). Both models scored 5 of 5 at the easy corner and 1 of 5 at the hard corner, so neither curve is flat and the search range is informative.

<!-- table:pilot -->
| Model | Tier | n | Accuracy | Wilson 95% |
| --- | --- | --- | --- | --- |
| haiku | easy | 5 | 1 | [0.57, 1] |
| haiku | hard | 5 | 0.2 | [0.036, 0.62] |
| luna | easy | 5 | 1 | [0.57, 1] |
| luna | hard | 5 | 0.2 | [0.036, 0.62] |
<!-- /table:pilot -->

## Key findings

All results are for one task family (pipe networks), two vision models and 168 calls per model: 48 Sobol points, 96 adaptive points and 24 held out. The fit uses the 144 non-holdout calls.

**1. Pipe count is the dial that matters.** At crossing rate 0.3 (about one overpass per three pipes), the model's 50% frontier along pipe count is:

<!-- table:pointbreaks -->
| Model | Dial | Degradation | Pointbreak | 95% CI | Status |
| --- | --- | --- | --- | --- | --- |
| haiku | n_pipes | 0 | 57.31 | [49.01, 68.88] | ok |
| haiku | n_pipes | 1 | 50.07 | [40.7, 59.43] | ok |
| luna | n_pipes | 0 | 50.51 | [42.31, 59.2] | ok |
| luna | n_pipes | 1 | 38.58 | [31.09, 47.16] | ok |
<!-- /table:pointbreaks -->

Plots: [accuracy](runs/main/figures/accuracy.png), [contour](runs/main/figures/contour.png), [reliability](runs/main/figures/reliability.png). Luna's frontier sits at fewer pipes than Haiku's. The 95% intervals for the two models overlap, and the intervals for clean and fully degraded images overlap for each model. The fitted coefficients for crossing rate and for degradation have 95% intervals that include zero for both models ([runs/main/haiku/fits.json](runs/main/haiku/fits.json), [runs/main/luna/fits.json](runs/main/luna/fits.json)). We did not show that crossings or image degradation hurt these models. We showed that more pipes do.

**2. The Frontier tasks are solvable from the structure.** On 30 tasks, the 20 Frontier tasks plus 10 of their counterfactual twins, a model that is given the scene as text, and a Codex model that writes a program over the scene, were compared with the image reading ([reports/ablation.json](reports/ablation.json)):

<!-- table:ablation -->
| Arm | Model | n | Accuracy | Wilson 95% |
| --- | --- | --- | --- | --- |
| code | codex | 30 | 1 | [0.89, 1] |
| text | haiku | 30 | 0.47 | [0.3, 0.64] |
| text | luna | 30 | 0.77 | [0.59, 0.88] |
| vision | haiku | 30 | 0.6 | [0.42, 0.75] |
| vision | luna | 30 | 0.63 | [0.46, 0.78] |
<!-- /table:ablation -->

The code arm answers all 30 correctly, so the answers are well defined and the failures are in reading and tracing, not in missing information. With 30 tasks each interval is wide. The vision arms of the two models overlap, and the text arm moves in opposite directions for the two models (Haiku lower than its vision score, Luna higher). We do not read that as a finding. The Codex model is called through OpenRouter (see Manual interventions).

**3. The models are predictable.** On the 24 held-out calls per model, the Brier score is 0.152 for Haiku and 0.126 for Luna ([reports/calibration.json](reports/calibration.json)). The bins are small, so the reliability plot is a rough check.

**4. The benchmark.** 60 tasks in three tiers chosen by Luna's predicted accuracy: Easy at 0.8 or higher, Frontier at 0.35 to 0.65 and Beyond at 0.2 or lower, 20 each, plus a counterfactual twin for each Frontier task that differs by one valve ([benchmark/v1/manifest.json](benchmark/v1/manifest.json)). The 10 reported tasks are:

<!-- table:tasks -->
| Tier | Task | p_hat haiku | p_hat luna | File |
| --- | --- | --- | --- | --- |
| easy | 646142fce8f53adc | 0.91 | 0.86 | [task.json](benchmark/v1/easy/646142fce8f53adc/task.json) |
| easy | 730af8b83f00c041 | 0.85 | 0.83 | [task.json](benchmark/v1/easy/730af8b83f00c041/task.json) |
| easy | 97efe25ab7579bc1 | 0.9 | 0.86 | [task.json](benchmark/v1/easy/97efe25ab7579bc1/task.json) |
| frontier | 8c96b44097dc32c8 | 0.59 | 0.47 | [task.json](benchmark/v1/frontier/8c96b44097dc32c8/task.json) |
| frontier | 90da4ac3337b67d1 | 0.56 | 0.37 | [task.json](benchmark/v1/frontier/90da4ac3337b67d1/task.json) |
| frontier | b9f2ddc7cabb816c | 0.66 | 0.55 | [task.json](benchmark/v1/frontier/b9f2ddc7cabb816c/task.json) |
| frontier | bf027c825d1d085a | 0.7 | 0.57 | [task.json](benchmark/v1/frontier/bf027c825d1d085a/task.json) |
| beyond | 734aff1ca70c3bad | 0.21 | 0.085 | [task.json](benchmark/v1/beyond/734aff1ca70c3bad/task.json) |
| beyond | 7f2dd42c42b2c674 | 0.31 | 0.13 | [task.json](benchmark/v1/beyond/7f2dd42c42b2c674/task.json) |
| beyond | acc251d9d56507a3 | 0.24 | 0.17 | [task.json](benchmark/v1/beyond/acc251d9d56507a3/task.json) |
<!-- /table:tasks -->

**5. Real-user phrasing.** 100 DIY plumbing questions were crawled with Firecrawl ([phrasing/sources.jsonl](phrasing/sources.jsonl)), and Claude extracted wording patterns from them ([phrasing/patterns.json](phrasing/patterns.json), **model-written**). The 8 casual templates are in [phrasing/templates.json](phrasing/templates.json) and were written before the crawl. Each of 30 tasks (the 20 Frontier tasks plus 10 of their twins) was asked twice on the same image, once with the formal question and once with a casual one that names a fixture as `F2 (Kitchen sink)` ([reports/phrasing.json](reports/phrasing.json)). The wording gap is small and not significant for either model (McNemar exact test, p 0.77 for Haiku and 1.0 for Luna). With 30 pairs the test can only detect a large gap, so this shows no big wording effect and not that wording never matters. Names are in the question, not drawn on the image, because the renderer cannot place long labels in dense scenes ([docs/decisions.md](docs/decisions.md)).

<!-- table:phrasing -->
| Model | Formal | Casual | Gap | 95% CI | p-value |
| --- | --- | --- | --- | --- | --- |
| haiku | 0.6 | 0.67 | -0.067 | [-0.29, 0.16] | 0.77 |
| luna | 0.63 | 0.67 | -0.033 | [-0.18, 0.11] | 1 |
<!-- /table:phrasing -->

## Hand check

A person traces 10 benchmark tasks by hand from the image alone and compares the result with the stored answer ([reports/hand_check.md](reports/hand_check.md)). The sheet is written and the traced answers are empty: not yet measured.

The automated validators:

<!-- table:validators -->
| Validator | Outcome | Evidence |
| --- | --- | --- |
| Answer independence | true | [answer_check.json](reports/answer_check.json) |
| Trivial-answer guard | 9163 rejected | [rejections.jsonl](reports/rejections.jsonl) |
| Label legibility | 0 rejected | [rejections.jsonl](reports/rejections.jsonl) |
| Twin validity | 0 rejected | [rejections.jsonl](reports/rejections.jsonl) |
| Blind baseline | flagged haiku: false, luna: false | [blind_baseline.json](reports/blind_baseline.json) |
| Rebuild hashes | true | [rebuild_check.json](reports/rebuild_check.json) |
| Hand check | n/a | [hand_check.md](reports/hand_check.md) |
| Holdout calibration | Brier haiku: 0.15, luna: 0.13 | [calibration.json](reports/calibration.json) |
| Calls haiku | 448 calls, 0.67 USD, 11 parse failures | [metrics.json](reports/metrics.json), [calls.parquet](runs/main/haiku/calls.parquet) |
| Calls luna | 448 calls, 0.83 USD, 28 parse failures | [metrics.json](reports/metrics.json), [calls.parquet](runs/main/luna/calls.parquet) |
| Mutation | 8 of 8 killed | [mutation.json](reports/mutation.json) |
| Test log | n/a | [test_log.txt](reports/test_log.txt) |
<!-- /table:validators -->

Sources: [rebuild_check](reports/rebuild_check.json) (20 of 20 tasks rebuild byte for byte), [answer_check](reports/answer_check.json) (80 of 80 answers match an independent solver), [blind_baseline](reports/blind_baseline.json) (an empty image scores 0 of 30 for both models, so the answer is not in the question), [mutation](reports/mutation.json) (8 of 8 deliberately wrong solvers are caught) and [rejections](reports/rejections.jsonl) (every scene or twin the generator threw away, with a reason).

## Evaluation settings

Fixed in [config.yaml](config.yaml) and hashed into every response-cache key: temperature 0, 6000 max tokens, images sent as base64 PNG at 1024 px on the long side, prompt version `v1`. The cache key also holds the model id, the provider, the system prompt, the question and the image bytes. The Anthropic request carries no `temperature` field because the model rejects it, and neither OpenRouter model lists `temperature` as supported, so temperature 0 may have no effect on live reruns. Replay from the cache is exact.

Recorded spend is $0.67 for Haiku, $0.83 for Luna and $0.71 for the Codex arm, all through OpenRouter. The Anthropic API does not return a cost, so Claude shows $0 ([reports/metrics.json](reports/metrics.json)). Each model had a $2 cap in each stage.

## Run in Docker

```bash
docker build -t pointbreak .
docker run --rm pointbreak
```

The container replays every model call from `cache/responses.db`, so no API key is needed. From a fresh clone with `--network none`, the build took 154 s and the run 421 s at commit `cf93f22` and exited 0 ([docs/docker.md](docs/docker.md)). The build context has changed since (`.dockerignore`), and that run has not been repeated on the current tree. A second person has not repeated this on another machine.

## Reused components

Design decisions, assumptions, model choices and the AI-tool declaration are in [docs/explanation.md](docs/explanation.md).

The phrasing test reads 100 questions from diy.stackexchange.com, crawled with Firecrawl on 2026-12-05 ([phrasing/sources.jsonl](phrasing/sources.jsonl)). Stack Exchange content is licensed CC BY-SA 4.0. The raw pages are kept in [phrasing/raw/](phrasing/raw) so the run replays offline.

networkx, numpy, scipy, statsmodels, pillow, opencv-python-headless, matplotlib, pytesseract, httpx, typer, pydantic, pandas, pyarrow, pyyaml, pytest.

## Manual interventions

Human decisions that changed a result, with the reasons in [docs/decisions.md](docs/decisions.md):

- **Max tokens 600 to 6000.** Both models are reasoning models and hidden reasoning tokens count toward the limit, so 600 truncated answers.
- **Pipe range 8 to 48, then 8 to 80.** At 8 to 48 pipes Luna's lowest predicted accuracy was 0.293 (first-run fit, commit ad3f7e9, at 48 pipes, crossing rate 0.6 and degradation 1), above the Beyond cutoff of 0.2, so the Beyond tier could not be filled. We widened the range and wrote the dense-scene sampler ([#101](https://github.com/Dijo-404/pointbreak/pull/101)) because plain scenes above 48 pipes were mostly trivial.
- **Reference model Haiku to Luna** for tiering, because Haiku's fitted accuracy stayed above the Beyond cutoff.
- **Spend cap** lowered from $15 to $2 before the real runs, while the credit balance was still unknown. The $2 and 900-call caps apply to each model in each stage, not to the whole run.
- **Phrasing names in the question.** The renderer failed to place everyday fixture names beside labels in dense scenes, so the image keeps bare labels and the question carries the names.
- **Codex through OpenRouter.** OpenAI's chat endpoint rejects `gpt-5.3-codex` (Responses API only), so the code arm calls `openai/gpt-5.3-codex` on OpenRouter.
- **Run in pieces.** The host ran out of memory twice during parallel runs, so later runs went one process at a time.
- **Figure fix.** A floating-point error bar below zero crashed the reliability plot, and error bars are now clipped at zero.

## Limitations

- One task family and two vision models. The code arm adds one Codex model and Claude only writes the failure summaries and extracts phrasing, so neither is a third vision model.
- 168 calls per model. Intervals on the pointbreaks are wide (16 to 20 pipes), and the two models' intervals overlap.
- Parse failures count as wrong answers: 11 of 168 for Haiku and 28 of 168 for Luna ([runs/main/*/calls.parquet](runs/main)). They cluster at large pipe counts and are probably token-limit truncation, which we did not confirm. Luna's lower frontier may partly come from this.
- The blind baseline passed (0% for both models), so there is no sign the question leaks the answer. The pilot curves are not flat.
- Crossing rate and degradation did not show a measurable effect, so the headline is about pipe count only.
- Scenes above 48 pipes come from the repaired sampler and are not stable against earlier generator versions. Scenes at 48 pipes or fewer are byte-identical to the original sampler.
- The OCR legibility check is not used. The benchmark was emitted without `tesseract`, and the Docker image leaves it out so replay matches. An audit with `tesseract` 5 in a container flagged 77 of 80 benchmark tasks as having an unreadable label, including [an easy task a person reads without trouble](benchmark/v1/easy/11f122db4d2dd370/image.png), so the check gives false alarms. Label placement is checked by geometry only, and the hand check covers legibility by eye.
- 14 of the 20 twins sit outside the 20% to 80% reach band that main tasks must meet: 12 reach more than 80% of fixtures and 2 reach none. Twins are only checked for an answer change, and a valve flip can raise or cut the reach.
- The hand check and the summary check are human steps that are not done yet.
- Stretch work is code only. The leak-isolation and lowest-pressure question types (`families/pipenet/leak.py`, `pressure.py`) and the item-response fit (`search/irt.py`) exist with tests, but the benchmark uses only the reachability question. The item-response fit was not run on real data: the search runs never evaluated the benchmark items, and two models cannot identify item parameters. The MCP server tests that start a client need `uv sync --extra mcp`. The pressure module needs `uv sync --extra hydraulics`, and `wntr` also needs `six`, which `uv.lock` does not list. The Laya cross-check (`attribution/laya.py`, extra `laya`) is tested with a fake predictor only: the real model's weights were not downloaded, so `reports/laya_checks.json` does not exist and no Laya result is claimed anywhere.
- The failure classifier cannot separate crossing-as-joint from other errors ([#92](https://github.com/Dijo-404/pointbreak/issues/92)).

## Team contribution

- **Dijo-404:** generator, harness, search, emitter, validators, report, the benchmark run and this README.
- **Sakthivel P (Sakthivel-P-cse):** hackathon dashboard questions ([#2](https://github.com/Dijo-404/pointbreak/issues/2)), the model-id research behind [docs/decisions.md](docs/decisions.md).

AI coding agents (Claude Code) wrote and reviewed much of the code through GitHub issues and pull requests. Pull requests #97 to #101 went through an independent review before merging.
