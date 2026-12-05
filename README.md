<p align="center"><img src="docs/media/readme/banner.png" width="100%" alt="Pointbreak. Find the exact point where each AI model breaks."></p>

<p align="center">
  <b>A visual benchmark that searches for the difficulty at which a vision model stops reading pipe networks correctly, with every answer computed in code.</b>
</p>

<p align="center"><b>Judging? Start with <a href="#judging-the-two-minute-path">the two-minute path</a>, <a href="#whats-real">what is real</a> and the <a href="#limitations">known limits</a>.</b></p>

<p align="center">
  <a href="#try-it-in-two-minutes">Try it</a> ·
  <a href="#how-the-pipeline-works">How it works</a> ·
  <a href="#the-full-walkthrough">The full walkthrough</a> ·
  <a href="#key-findings">Findings</a> ·
  <a href="#whats-real">What's real</a> ·
  <a href="#run-from-source">Run from source</a>
</p>

<p align="center">
  <b>Live now, no account needed:</b>
  <a href="https://pointbreak-five.vercel.app">web app</a> ·
  <a href="https://pointbreak-five.vercel.app/results">results</a> ·
  <a href="https://pointbreak-five.vercel.app/benchmark">benchmark</a> ·
  <a href="https://pointbreak-five.vercel.app/docs">docs</a>
</p>

<p align="center">
  <img alt="Python 3.11" src="https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white">
  <img alt="Next.js 16" src="https://img.shields.io/badge/Next.js-16-0B0B0B?logo=nextdotjs&logoColor=white">
  <img alt="Benchmark: 60 tasks and 20 twins" src="https://img.shields.io/badge/benchmark-60%20tasks%20%2B%2020%20twins-4CC2D6">
  <img alt="Replay needs no API key" src="https://img.shields.io/badge/replay-no%20API%20key-E8A84E?logo=docker&logoColor=white">
  <img alt="MIT license" src="https://img.shields.io/badge/license-MIT-F4F2ED">
</p>

<p align="center"><a href="https://github.com/Dijo-404/pointbreak/blob/demo-video/videos/pointbreak-demo/renders/video.mp4"><img src="docs/media/readme/poster.png" width="820" alt="Watch the demo video (2:35)"></a></p>

Innodata AI Hackathon 2026, Track 2 (Visual Task Factory). Submissions close 6 Dec 2026, 11:55 PM IST.

## Judging: the two-minute path

No account, no keys.

1. Read the [results page](https://pointbreak-five.vercel.app/results): pointbreaks, ablation, validators and calibration, each labelled estimated, measured or predicted.
2. Open any task on the [benchmark page](https://pointbreak-five.vercel.app/benchmark) and trace the water yourself.
3. If you have longer (about 12 minutes), replay every recorded model call: `docker build -t pointbreak . && docker run --rm --network none pointbreak`.
4. Check the claims against the files in [reports/](reports), [runs/](runs) and [benchmark/](benchmark). Every number below comes from one of them.

## What it does

<table>
<tr>
<td width="33%" valign="top"><img src="docs/media/readme/search.gif" alt="The fitted accuracy chart switching between clean and degraded images"><br><b>It finds the breaking point.</b><br>Pipe count, crossing rate and image degradation are searched until each model's accuracy crosses 50%, with a 95% interval.</td>
<td width="33%" valign="top"><img src="docs/media/readme/benchmark.gif" alt="Filtering the benchmark by tier"><br><b>It ships a calibrated benchmark.</b><br>60 tasks in Easy, Frontier and Beyond tiers, plus a twin for each Frontier task that differs by one valve.</td>
<td width="33%" valign="top"><img src="docs/media/readme/review.gif" alt="Reviewing one task: the image, the stored answer and the model's answer"><br><b>It lets you check every answer.</b><br>Run your own model, review each task beside the stored answer, and export a report.</td>
</tr>
</table>

The first two clips are screen recordings of the live app. The third is a local replay of recorded GPT-6 Luna answers in a local build of the web app, not a live account.

## Problem statement

Most visual benchmarks set difficulty by hand and report one accuracy number. That number depends on dial settings the authors picked, so it says little about where capability ends. Pointbreak replaces hand-tuned dials with a search. It generates pipe-network tasks with code-computed answers, queries each model at adaptively chosen difficulty settings, fits P(correct) against the dials and reports the 50% frontier with a 95% confidence interval.

## Try it in two minutes

Open https://pointbreak-five.vercel.app. Visitors can read the results and browse the benchmark without an account. With an account:

1. Add an OpenRouter key.
2. Run the quick (12 tasks) or full (80 tasks) benchmark on your own model, under a spend cap.
3. Review every task and export a research report as Markdown or HTML.

Details are in [web/README.md](web/README.md). The old static page is kept in [site/index.html](site/index.html).

<details>
<summary>Use it from Claude Desktop, Claude Code or Cursor (MCP)</summary>

Any MCP client can fetch tasks, generate new ones and score answers through the `pointbreak-mcp` server: see [docs/mcp.md](docs/mcp.md).
</details>

## How the pipeline works

<p align="center"><img src="docs/media/readme/architecture.png" width="100%" alt="Architecture: generator, harness, frontier search, emitter and validators, with a response cache, Docker replay and the web app"></p>

Six components in a line with one loop: generator, harness, frontier search, benchmark emitter, validators and report. The search sends new difficulty settings back to the generator until each model's 50% point is pinned down. The full design is in [docs/technical.md](docs/technical.md) and the data formats are in [docs/contracts.md](docs/contracts.md).

1. **Generate.** A seed and three dial settings build a pipe network and its answer, computed by graph reachability.
2. **Query.** The harness asks the model and stores every response in `cache/responses.db`.
3. **Search.** 48 Sobol points, then 96 adaptive points, fit P(correct); 24 more are held out.
4. **Emit.** Tasks are binned into three tiers, and each Frontier task gets a counterfactual twin.
5. **Validate.** Independent checks write their evidence to [reports/](reports).

## The full walkthrough

2:35, narrated. One task from drawing to answer, the search for the pointbreak, a counterfactual twin, the web app and the pipeline: [watch the video](https://github.com/Dijo-404/pointbreak/blob/demo-video/videos/pointbreak-demo/renders/video.mp4) (on the `demo-video` branch).

The run, task review and report scenes are a local replay of recorded GPT-6 Luna answers and are labelled that way on screen. The voice is generated locally with Kokoro TTS, the music is synthesized, and Claude Code wrote the script and the composition.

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

<p align="center"><img src="runs/main/figures/accuracy.png" width="820" alt="Fitted accuracy against the difficulty dials for Haiku and Luna"></p>

### 1. Pipe count is the dial that matters

At crossing rate 0.3 (about one overpass per three pipes), the model's 50% frontier along pipe count is:

<!-- table:pointbreaks -->
| Model | Dial | Degradation | Pointbreak | 95% CI | Status |
| --- | --- | --- | --- | --- | --- |
| haiku | n_pipes | 0 | 57.31 | [49.01, 68.88] | ok |
| haiku | n_pipes | 1 | 50.07 | [40.7, 59.43] | ok |
| luna | n_pipes | 0 | 50.51 | [42.31, 59.2] | ok |
| luna | n_pipes | 1 | 38.58 | [31.09, 47.16] | ok |
<!-- /table:pointbreaks -->

Plots: [accuracy](runs/main/figures/accuracy.png), [contour](runs/main/figures/contour.png), [reliability](runs/main/figures/reliability.png). Luna's frontier sits at fewer pipes than Haiku's. The 95% intervals for the two models overlap, and the intervals for clean and fully degraded images overlap for each model. The fitted coefficients for crossing rate and for degradation have 95% intervals that include zero for both models ([runs/main/haiku/fits.json](runs/main/haiku/fits.json), [runs/main/luna/fits.json](runs/main/luna/fits.json)). We did not show that crossings or image degradation hurt these models. We showed that more pipes do.

### 2. The Frontier tasks are solvable from the structure

On 30 tasks, the 20 Frontier tasks plus 10 of their counterfactual twins, a model that is given the scene as text, and a Codex model that writes a program over the scene, were compared with the image reading ([reports/ablation.json](reports/ablation.json)):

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

### 3. The models are predictable

On the 24 held-out calls per model, the Brier score is 0.152 for Haiku and 0.126 for Luna ([reports/calibration.json](reports/calibration.json)). The bins are small, so the reliability plot is a rough check.

### 4. The benchmark

60 tasks in three tiers chosen by Luna's predicted accuracy: Easy at 0.8 or higher, Frontier at 0.35 to 0.65 and Beyond at 0.2 or lower, 20 each, plus a counterfactual twin for each Frontier task that differs by one valve ([benchmark/v1/manifest.json](benchmark/v1/manifest.json)). The 10 reported tasks are:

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

### 5. Real-user phrasing

100 DIY plumbing questions were crawled with Firecrawl ([phrasing/sources.jsonl](phrasing/sources.jsonl)), and Claude extracted wording patterns from them ([phrasing/patterns.json](phrasing/patterns.json), **model-written**). The 8 casual templates are in [phrasing/templates.json](phrasing/templates.json) and were written before the crawl. Each of 30 tasks (the 20 Frontier tasks plus 10 of their twins) was asked twice on the same image, once with the formal question and once with a casual one that names a fixture as `F2 (Kitchen sink)` ([reports/phrasing.json](reports/phrasing.json)). The wording gap is small and not significant for either model (McNemar exact test, p 0.77 for Haiku and 1.0 for Luna). With 30 pairs the test can only detect a large gap, so this shows no big wording effect and not that wording never matters. Names are in the question, not drawn on the image, because the renderer cannot place long labels in dense scenes ([docs/decisions.md](docs/decisions.md)).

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

## What's real

| | Status | Detail |
| --- | --- | --- |
| Pointbreaks for Haiku and Luna | **Measured, wide intervals** | 168 calls per model; the intervals of the two models overlap |
| Benchmark v1 | **Built** | 60 tasks and 20 twins; 80 of 80 answers match an independent solver |
| Offline replay | **Works** | `docker run` replays every model call; not yet repeated by a second person on another machine |
| Web app | **Live** | [pointbreak-five.vercel.app](https://pointbreak-five.vercel.app) on Vercel with Supabase |
| Crossing rate and degradation effects | **Not shown** | both coefficient intervals include zero for both models |
| Hand check and summary check | **Not done** | the sheets are written and empty |
| Leak and pressure question types, item-response fit | **Code only** | tested, not used by the benchmark |
| Laya cross-check | **Fake predictor only** | the real weights were not downloaded, so no Laya result is claimed |

## Evaluation settings

Fixed in [config.yaml](config.yaml) and hashed into every response-cache key: temperature 0, 6000 max tokens, images sent as base64 PNG at 1024 px on the long side, prompt version `v1`. The cache key also holds the model id, the provider, the system prompt, the question and the image bytes. The Anthropic request carries no `temperature` field because the model rejects it, and neither OpenRouter model lists `temperature` as supported, so temperature 0 may have no effect on live reruns. Replay from the cache is exact.

Recorded spend is $0.67 for Haiku, $0.83 for Luna and $0.71 for the Codex arm, all through OpenRouter. The Anthropic API does not return a cost, so Claude shows $0 ([reports/metrics.json](reports/metrics.json)). Each model had a $2 cap in each stage.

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

## Run in Docker

```bash
docker build -t pointbreak .
docker run --rm pointbreak
```

<details>
<summary>What the replay was checked against</summary>

The container replays every model call from `cache/responses.db`, so no API key is needed. From a fresh clone with `--network none`, the build took 162 s and the run 529 s at commit `cb4ed4f` and exited 0, and every file in `reports/` except `test_log.txt` came out byte-identical to the committed copy ([docs/docker.md](docs/docker.md)). A second person has not repeated this on another machine.
</details>

## Run from source

Needs [uv](https://docs.astral.sh/uv/) and Python 3.11. Replay also needs `libfribidi`, without which the images differ and the cache misses ([docs/docker.md](docs/docker.md)). The web app also needs Node and npm.

```bash
git clone https://github.com/Dijo-404/pointbreak.git && cd pointbreak
uv sync
POINTBREAK_MODE=replay make all     # replays from cache/responses.db and rewrites reports/
```

<details>
<summary>Lint and test (no keys needed)</summary>

```bash
uv run ruff check . && uv run pytest
(cd web && npm ci && npm test)
```
</details>

<details>
<summary>Run the web app locally</summary>

```bash
cd web
cp .env.example .env.local          # fill in the four values
npm install && npm run dev
```

Apply `web/supabase/migrations/0001_init.sql` to the database first. See [web/README.md](web/README.md).
</details>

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

## Repo map

| Part | Where |
| --- | --- |
| Scene generator and answer engine | `src/pointbreak/families` |
| Model backends, response cache, answer parsing | `src/pointbreak/harness` |
| Frontier search and fit | `src/pointbreak/search` |
| Tiers and counterfactual twins | `src/pointbreak/emit` |
| Validators | `src/pointbreak/checks` |
| Ablation, failure attribution, phrasing test | `src/pointbreak/ablation`, `src/pointbreak/attribution`, `src/pointbreak/phrasing` |
| Figures and README tables | `src/pointbreak/report` |
| Web app (Next.js, Supabase) | `web` |
| Benchmark, run data and evidence | `benchmark/v1`, `runs/main`, `reports` |
| Design, contracts, decisions | `docs` |

## Team contribution

- **Dijo-404:** generator, harness, search, emitter, validators, report, the benchmark run and this README.
- **Sakthivel P (Sakthivel-P-cse):** hackathon dashboard questions ([#2](https://github.com/Dijo-404/pointbreak/issues/2)), the model-id research behind [docs/decisions.md](docs/decisions.md).

AI coding agents (Claude Code) wrote and reviewed much of the code through GitHub issues and pull requests. Pull requests #97 to #101 went through an independent review before merging.

Want to help? Read [CONTRIBUTING.md](CONTRIBUTING.md) and claim an open issue.

## License

[MIT](LICENSE).

AI usage: [docs/explanation.md](docs/explanation.md#tools-and-ai-declaration).
