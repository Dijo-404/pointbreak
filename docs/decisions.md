# Decisions

Answers to the open questions, each with its date, source and checker. Anything marked open is still an assumption.

The facts under "Other facts that change the plan" were read from the Hack2skill submission page, the organiser guide ("Innodata AI Hackathon - Participant Submission Process and Guidelines") and the public event page on 2026-12-03.

## Answered

| Question | Answer | Date | Source | Checked by |
| --- | --- | --- | --- | --- |
| Team size | 1 to 4 people, solo allowed. | 2026-12-03 | organiser guide "Innodata AI Hackathon - Participant Submission Process and Guidelines" | Dijo-404 |
| Are a deck and a video required? | Yes. The form marks "Demo Video Link" and "Upload your solution deck" (PDF, up to 5 MB) as required. | 2026-12-03 | [submission form](https://hack2skill.com/event/innodata/dashboard/submissions/6aeb0aaf6808a5c6d6557fd3) (login needed) | Dijo-404 |

## Model credits

- **Answer:** open. The guide keeps model API access "within event usage limits", with keys in environment variables. The idea-deck template mentions organiser-provided Claude Code subscriptions and event model API credits. No credit balance, rate limit or OpenRouter route is confirmed.
- **Date:** 2026-12-04
- **Source:** organiser guide "Innodata AI Hackathon - Participant Submission Process and Guidelines" and the [deck template](https://docs.google.com/presentation/d/1fXZJ86GvJ-UnR4C7CkeWoTnzNqC7-gznV7efty8Su50/edit?usp=sharing), as read on 3 Dec. The dashboard was not reached on 4 Dec.
- **Checked by:** Sakthivel-P-cse (via Claude Code)
- **Owner and next check:** Sakthivel-P-cse, 2026-12-05

## Vision model IDs

- **Answer:** `anthropic/claude-haiku-5.5` and `openai/gpt-6-luna` are both listed on OpenRouter with image input, each at $0.10 per million input tokens and $0.50 per million output tokens. Track 2 does not mandate either. The guide only requires every model and tool to be declared, so we keep both. Access with our own key is not tested.
- **Date:** 2026-12-04
- **Source:** [OpenRouter model list](https://openrouter.ai/api/v1/models), organiser guide "Innodata AI Hackathon - Participant Submission Process and Guidelines"
- **Checked by:** Sakthivel-P-cse (via Claude Code)
- **Caveat:** neither model lists `temperature` in `supported_parameters`, so `temperature: 0` may have no effect. Live reruns can differ. Replay from the cache is unaffected. The Anthropic backend sends no `temperature` at all: `claude-haiku-5-5` rejects it with 400 ("`temperature` is deprecated for this model").

## Codex model ID

- **Answer:** `openai/gpt-5.3-codex` through OpenRouter (`provider: openrouter`, `role: code`). The OpenAI backend calls `v1/chat/completions`, which rejects this model with 404, but OpenRouter serves it on chat completions (one test call returned 200 on 2026-12-05). The code arm is a Codex model routed through OpenRouter, not the OpenAI endpoint, and the tools declaration says so.
- **Earlier proposal, not used:** open until it is checked on our OpenAI dashboard. Proposed: `gpt-6.2-sol`, which supports `v1/chat/completions`, the endpoint our OpenAI backend calls. `gpt-5.3-codex` is not usable with that backend: it is Responses-only, deprecated, and shuts down on 1 Apr 2027 with `gpt-6.2-sol` as the listed replacement.
- **Date:** 2026-12-04
- **Source:** OpenAI docs for [gpt-6.2-sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol), [gpt-5.3-codex](https://developers.openai.com/api/docs/models/gpt-5.3-codex) and [deprecations](https://developers.openai.com/api/docs/deprecations)
- **Checked by:** Sakthivel-P-cse (via Claude Code)
- **Owner and next check:** Sakthivel-P-cse, 2026-12-05. Make one test call first: whether the model accepts the `temperature` and `max_tokens` fields the backend sends is not verified.

## Track 2 format checker and reported task count

- **Answer:** open. Neither the form nor the guide mentions a checker or a task count. We keep 10 reported tasks.
- **Date:** 2026-12-04
- **Source:** [submission form](https://hack2skill.com/event/innodata/dashboard/submissions/6aeb0aaf6808a5c6d6557fd3) (login needed) and organiser guide "Innodata AI Hackathon - Participant Submission Process and Guidelines", as read on 3 Dec. A public web search on 4 Dec found nothing further.
- **Checked by:** Sakthivel-P-cse (via Claude Code)
- **Owner and next check:** Sakthivel-P-cse, 2026-12-05

## README headings

- **Answer:** open. No dashboard or guide list has been found, so the list under "README headings" in [technical.md](technical.md) stays unchanged: Problem statement, How the pipeline works, How the tasks were made hard and why the models failed, Pilot results, Key findings, Hand check, Evaluation settings, Run in Docker, Reused components, Manual interventions, Limitations, Team contribution. It comes from other participants' reports.
- **Date:** 2026-12-04
- **Source:** [technical.md](technical.md), [submission form](https://hack2skill.com/event/innodata/dashboard/submissions/6aeb0aaf6808a5c6d6557fd3) (login needed) and organiser guide "Innodata AI Hackathon - Participant Submission Process and Guidelines"
- **Checked by:** Sakthivel-P-cse (via Claude Code)
- **Owner and next check:** Sakthivel-P-cse, 2026-12-05

## Other facts that change the plan

- The form deadline is 06/12/2026 11:55 PM IST, not 11:59 PM. Submit by 8 PM IST on 6 Dec.
- The challenge dropdown offers "Coding Task Factory" and "Visual Task Factory". Pick "Visual Task Factory".
- The form text about Harbor 0.25.x and the pallets, zod and jsoncpp repositories describes Track 1. The guide describes Track 2 as "select your own image family and define a visual problem with practical impact". The public event page (Challenge 02, Visual Task Factory) asks for a pipeline that generates synthetic images and visual questions, verified answers, and a framework that shows where multimodal AI succeeds or struggles. It names no repository or Harbor requirement, so those rules do not apply to Pointbreak. The form text is shown above the Challenges dropdown for every track, so a written confirmation from the organisers is still worth getting.
- The guide asks both tracks for five deliverables: runnable source with setup instructions, sample outputs, validation evidence (test logs, execution metrics, failure cases, documented manual fixes), a technical explanation (design decisions, assumptions, reused components, model choices, variation strategy) and a walkthrough video. Mutation testing is "strongly recommended".
- Judges run submissions in a standard Docker environment, and automated reliability beats manual corrections.
- The public event page lists the official weighted criteria: Working Implementation 25%, Accuracy and Validation 25%, Meaningful Variation 20%, Originality and Engineering 15%, Practical Impact and Clarity 15%. These match the rubric in the technical doc. The guide's three unweighted criteria (Implementation and Repeatability, Validity and Validation Evidence, Task Quality and Novelty) are the same themes and are the Track 1 emphasis. Target both.
- Finalists present live on 20 Dec 2026.
- The idea-deck template is an 11-slide Google Slides file, linked from the form as "Click here to download template".

## Search range and reference model

- **Decision:** `n_pipes` runs 8 to 80 and the Beyond-tier reference model is Luna.
- **Why:** with 8 to 48 pipes the first real search put Haiku's 50 percent point beyond the range and Luna's fitted accuracy never fell to the Beyond cutoff (0.20), so no Beyond tasks could be drawn. The dense sampler (#96) makes scenes above 48 pipes buildable.
- **Date:** 2026-12-04
- **Source:** `runs/main` fits from the first real run (commit ad3f7e9) and the pilot gate in [technical.md](technical.md).

## Max tokens 600 to 6000

- **Decision:** `settings.max_tokens` is 6000, up from 600.
- **Why:** both vision models spend hidden reasoning tokens, and those count toward the limit.
- **Effect:** `max_tokens` is hashed into every cache key, so replay uses only answers recorded at 6000.
- **Date:** 2026-12-04
- **Source:** commit ad3f7e9 and the closing comment on issue 31.

## Spend cap 15 to 2 USD

- **Decision:** `budget.max_usd` is 2, down from 15. `max_calls` stays 900.
- **Why:** not recorded beyond the commit message ("for the real runs"). The credit balance was still unknown at the time (issue 2 and "Model credits" above).
- **Effect:** `Client` checks both caps against its own count of calls that reach the API, and each stage makes one `Client` per model, so the caps apply to each model in each stage, not to the whole run.
- **Date:** 2026-12-04
- **Source:** commit 4fc76ac ("lower max_usd to 2 for the real runs") and `harness/client.py`.

## Phrasing test: names in the question, not on the image

- **Answer:** the phrasing test no longer draws everyday fixture names on the image. The image is the benchmark image with bare labels such as `F2`, and the casual question names the fixture as `F2 (Kitchen sink)`. This is option 3 from the blocker comment on issue 74.
- **Why:** the renderer finds no clear spot for a long label in dense scenes. Issue 74 measured 127 of 198 scenes failing even with an extended search, and the first real phrasing run failed on `F1 Laundry tub`.
- **Effect:** the formal and casual questions now share the same image, so the paired difference measures wording only. The test no longer checks whether names drawn beside labels help or hurt reading.
- **Date:** 2026-12-05
- **Checked by:** Dijo-404 (via Claude Code)

## OCR legibility check is not used (superseded 2026-12-08)

- **Answer:** the Docker image no longer installs `tesseract-ocr`, so the legibility check is skipped there and on the development machine, as it was when the benchmark was emitted.
- **Why:** with `tesseract` installed, `make all` in Docker rejected almost every candidate in `emit` and then crashed on an unbuildable scene. An audit of the finished benchmark in a container with `tesseract` flagged 77 of 80 tasks as having an unreadable label, including easy task `11f122db4d2dd370`, whose labels are plainly readable. The check gives false alarms.
- **Effect:** replay in Docker rebuilds the same benchmark as the host. Legibility is covered by the geometric label-placement check and by the hand check.
- **Update 2026-12-08:** the check now OCRs each label crop (upscaled 3x, binarised, `--psm 7`, whitelist `FV0-9`, similarity at least 0.5) and flags 0 of 80 tasks with `tesseract` 5.5.0. Docker still leaves `tesseract` out, so replay is unchanged.
- **Date:** 2026-12-05
- **Checked by:** Dijo-404 (via Claude Code)

## Docker image needs fribidi for identical images

- **Answer:** the Dockerfile installs `libfribidi0`. Without it Pillow has no `raqm` text layout in the container, labels render with different pixels, and every cache key changes, so replay fails with `CacheMiss`.
- **Why:** the host renders with `raqm`, `fribidi` and `harfbuzz`, and the recorded runs were made there. The slim base image has none of them. Forcing the basic layout everywhere would have changed every recorded image and invalidated the cache.
- **Check:** `features.check("raqm")` is true on both after the change, and the prepared PNG of pilot task `939d165d2ecf8622` has the same hash on the host and in the container.
- **Date:** 2026-12-05
- **Checked by:** Dijo-404 (via Claude Code)

## Stretch modules: IRT without py-irt, pressure needs six

- **IRT:** `search/irt.py` is a small numpy and scipy fit of a two-parameter model. It does not use `py-irt`, which pulls in torch and would bloat the Docker image, so the `irt` extra from issue 41 was not added. It was not run on real data. Benchmark task ids do not appear in `runs/main/*/calls.parquet`, so no item has a response from both models, and `run` raises instead of writing an empty report. With two models the item parameters would be set mostly by the priors anyway.
- **Pressure:** `wntr` 1.5.0 imports `six`, which `uv.lock` does not list. The tests skip without the `hydraulics` extra and pass with it plus `six`. Fixed 2026-12-08: `six` is now in the `hydraulics` extra and `uv.lock`.
- **PipeNet:** `answer` now raises `ValueError` for a question that is not the formal one or a stretch question, instead of ignoring the text. Every caller in the repository passes a stored task question. The default `question_types=("reach",)` is byte-identical to before (tested).
- **Date:** 2026-12-05
- **Checked by:** Dijo-404 (via Claude Code)

## Laya cross-check: code only (superseded 2026-12-08)

- **Answer:** `attribution/laya.py` is implemented and tested with a fake predictor. It was not run on the real model, so there is no `reports/laya_checks.json` and no Laya result is used in the README, the deck or the explanation.
- **Why:** running it needs the `laya` package and a checkpoint download of the 421M-parameter model, which was not approved for this run. The model card gives repo `convaiinnovations/laya`, revision `ed6524f5ce8961e6b8dbd25004fa9b8ac8e80ec5`, licence Apache 2.0. The card's `Router()` takes no revision argument, so the revision is recorded in the report but not enforced at load time.
- **Update 2026-12-08:** run on the real model at the pinned revision on CPU (`laya.Agent`, which enforces the revision). Agreement with the deterministic classes is 0.15 to 0.68 and calibration accuracy at probability 0.9 or higher is 0.305 (n=200), so it stays an auxiliary signal ([reports/laya_checks.json](../reports/laya_checks.json)).
- **Lock:** the `laya` extra adds 46 packages (the torch stack) to `uv.lock`. The pins of every package in the default install are unchanged, and `uv lock --check` passes.
- **Date:** 2026-12-05
- **Checked by:** Dijo-404 (via Claude Code)

## Web app: accounts, keys and runs

- **Answer:** `web/` is a Next.js app on Vercel with Supabase for sign-in and storage (project `pointbreak`, region ap-south-1). A user adds an OpenRouter key, which is checked with OpenRouter, encrypted with AES-256-GCM (key in a Vercel secret) and stored. Browsers cannot read the encrypted value (column privilege) and only the server decrypts it to call the model the user chose. Runs are executed one task per request from the user's open tab, with a spend cap that pauses the run.
- **Checked:** a mock OpenRouter drove a full 80-task run on a local build against the real Supabase project (sign-in, key add, run, results, task review, report). Row-level security was tested: the ciphertext column returns 403 to signed-in users, anonymous reads return nothing, and users cannot insert results. On production, a throwaway user with a fake key reached OpenRouter and got a 401, which marks the run failed with a clear message.
- **Not checked:** a run against the real OpenRouter with a valid key has not been run, so cost and timing figures on the new-run page are estimates. Email sign-up depends on Supabase's built-in mail sender, which is rate limited, and email confirmation is left on.
- **Date:** 2026-12-05
- **Checked by:** Dijo-404 (via Claude Code)

## Matched twins in benchmark v1.1 (2026-12-08)

- **Answer:** each Frontier task's twin is chosen from every single-valve flip so that both scenes stay in the reach band [0.2, 0.8], the band main tasks must meet. 20 of 20 twins are in the band, and 5 Frontier tasks were replaced to get there. `benchmark/v1.1` is the set. The reported model results still use v1, and the ablation and phrasing tests still use v1 twins.
- **Why:** 14 of the 20 v1 twins sit outside the band (12 reach more than 80% of fixtures, 2 reach none). A twin outside the band does not match the main-task rule.
- **Source:** [benchmark/v1.1/manifest.json](../benchmark/v1.1/manifest.json) (`twin_strategy` matched, `twin_band`), checks from `make emit-v11-verify`.
- **Open:** no model has been run on v1.1 yet.
- **Date:** 2026-12-08
- **Checked by:** Claude Code (docs owner), from the files named

## MCP score no longer reveals benchmark keys (2026-12-08)

- **Answer:** `score` with a `task_id` returns only `correct`, `parsed` and `parse_fail`. It no longer returns the reference answer or the Jaccard score. A `handle` from `make_task` still returns the reference, because that task was generated for the caller.
- **Why:** a public benchmark id that returned its reference would hand out the answer key for every task.
- **Source:** [src/pointbreak/mcp_server.py](../src/pointbreak/mcp_server.py) `score`, and [docs/mcp.md](mcp.md).
- **Date:** 2026-12-08
- **Checked by:** Claude Code (docs owner), from the files named

## Fifth model family: Llama 4 Maverick (2026-12-08)

- **Answer:** Llama 4 Maverick (`meta-llama/llama-4-maverick`, via OpenRouter) is the fifth family, under the alias `llama4`. It was searched and fitted. Mistral Small was not searched.
- **Why:** Llama 4 passed the pilot (easy 0.8, hard 0.0). Mistral failed it, with easy accuracy 0.2 on 5 tasks and a flat curve ([runs/extra/pilot.json](../runs/extra/pilot.json)). Llama 4's parse-failure rate is 0.24 ([reports/comparison.json](../reports/comparison.json)), and those failures count as wrong, so its curve is biased low.
- **Open:** Mistral needs a decision: drop it, or pin a different vision model.
- **Date:** 2026-12-08
- **Checked by:** Claude Code (docs owner), from the files named
