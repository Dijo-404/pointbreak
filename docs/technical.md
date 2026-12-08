# Pointbreak — Technical Implementation Doc

Dec 3, 2026 · @VerixAI

*Find the exact point where each AI model breaks.* Innodata AI Hackathon 2026 · Track 2 (Visual Task Factory)

## Overview

Pointbreak finds the difficulty setting where each multimodal model's accuracy falls to 50%, then ships a benchmark calibrated around that point. It is a Track 2 (Visual Task Factory) entry; submissions close 6 Dec 2026, 11:55 PM IST (per the submission form).

**The problem.** Most Track 2 entries set difficulty by hand and report one accuracy number. That number depends on dial settings the team picked, so it says little about where capability actually ends. Pointbreak replaces hand-tuned dials with a search and reports a curve and a threshold, each with a confidence interval.

**What it does**

1. Generates visual tasks from seeds, with answers computed by code, never by a model.
2. Treats the generator's difficulty dials as a search space.
3. Queries models at adaptively chosen settings and fits P(correct) against the dials.
4. Reports each model's 50% frontier, its "pointbreak", with a 95% CI.
5. Emits a benchmark split into Easy, Frontier and Beyond tiers.

**MVP goals by 6 Dec**

- One task family, pipe networks (`pipenet`), with 3 searched parameters.
- Two models via OpenRouter (`anthropic/claude-haiku-5.5` and `openai/gpt-6-luna`), about 170 calls each.
- A fitted frontier per model with bootstrap CIs, plus the headline plot.
- At least 10 reported tasks and a full tiered benchmark, all rebuildable from seeds.
- One Docker command that replays every model call from cache, with no API key.

**Non-goals:** training models, 3D rendering, and a second task family before the MVP works. A web UI was a non-goal for the MVP; one was added after it and is live at https://pointbreak-five.vercel.app ([decisions.md](decisions.md)).

**Why pipe networks first.** No public entry covers them, and "which fixtures get water?" has an exact answer whose difficulty grows smoothly with network size. Blood-bank labels or bilingual documents plug into the same interface later.

| Rubric criterion | Weight | What Pointbreak shows |
| --- | --- | --- |
| Implementation & repeatability | 25% | `make all` in Docker; seed rebuild gives identical SHA-256 hashes; offline replay from the response cache |
| Validity & validation evidence | 25% | Model-free answers; reach, label-placement, blind-baseline and twin validators; Wilson and bootstrap CIs; held-out calibration check |
| Meaningful variation | 20% | Three independent difficulty axes, randomised layout, fonts and labels, tiers from easy to beyond-frontier, and a formal vs real-user phrasing test |
| Original approach & engineering judgement | 15% | Adaptive frontier search instead of hand tuning; a named failure mode (crossing vs joint) |
| Practical impact & communication | 15% | Reading pipe networks is a physical-AI skill for inspection and maintenance; one plot names each model's pointbreak |

## System architecture

Pointbreak is six components in a line, with one loop: the frontier search sends new difficulty settings back to the generator until each model's 50% point is pinned down.

&#91;embedded content: Pointbreak pipeline · 6 components, 1 search loop\]

The loop is what sets Pointbreak apart. Each round's fit chooses the next batch of settings, so calls concentrate near each model's breaking point instead of being spread evenly.

**Design principles**

- **Answers come from code.** The answer engine reads the scene graph; no model is ever asked for ground truth.
- **One seed per task.** Every random choice flows from `task_seed()`, so any task rebuilds byte for byte.
- **Every model call is cached.** Every number in the README comes from a response judges can replay.
- **Families are plugins.** Search, harness and emitter see only dials, images, questions and answers.
- **Evidence is a file.** Each validator writes to `reports/`, and the README links to it.

## Task families

Every task family implements one small interface, so the search, harness and emitter never know what is being drawn. The MVP ships one family, `pipenet`.

### Plugin interface

```python
from dataclasses import dataclass
from typing import Protocol
import numpy as np
from PIL import Image

@dataclass(frozen=True)
class ParamSpec:
    low: float
    high: float
    kind: str  # "int" | "float"

@dataclass
class Task:
    task_id: str          # sha256 of (family, params, index, global_seed)[:16]
    family: str
    params: dict          # natural units, e.g. {"n_pipes": 24, ...}
    seed: int
    scene: dict           # JSON-serialisable ground truth
    question: str
    answer: list[str]     # canonical, sorted
    image: Image.Image

class TaskFamily(Protocol):
    name: str
    params: dict[str, ParamSpec]          # the searched dials
    def sample_scene(self, params: dict, rng: np.random.Generator) -> dict: ...
    def make_question(self, scene: dict, rng: np.random.Generator) -> str: ...
    def answer(self, scene: dict, question: str) -> list[str]: ...   # model-free
    def render(self, scene: dict, params: dict, rng: np.random.Generator) -> Image.Image: ...
    def validate(self, task: Task) -> list[str]: ...                 # [] means OK
```

### Seeds

Every task's randomness comes from one integer, so any task can be rebuilt exactly.

```python
def task_seed(family: str, x: tuple[float, ...], index: int, global_seed: int) -> int:
    key = f"{family}|{','.join(f'{v:.6f}' for v in x)}|{index}|{global_seed}"
    return int.from_bytes(hashlib.sha256(key.encode()).digest()[:8], "big")

rng = np.random.default_rng(task_seed(...))  # passed to sample_scene, make_question, render
```

No call anywhere uses Python's global `random` or NumPy's global state. A unit test rebuilds 20 tasks and compares hashes.

### Reference family: pipenet

A `pipenet` task shows a plumbing plan and asks which fixtures receive water. The answer comes from graph reachability, so it is exact and cheap.

**Scene generation**

1. Build a grid graph sized to `n_pipes` and take a random spanning tree (random edge weights, `networkx.minimum_spanning_tree`). Trim it to `n_pipes` edges.
2. Put the **source** on a border leaf. Label the other leaves as fixtures F1…Fk, shuffled so labels carry no positional hint.
3. Place valves V1…Vm on random edges; close 20–40% of them (uniform per seed).
4. Add **overpass pipes** for `crossing_rate`: extra pipes routed straight across existing pipes without joining them. In the graph they connect only at their own endpoints.
5. Resample if fewer than 20% or more than 80% of fixtures are reachable, so answers are never trivially "none" or "all". Log each resample in the rejection log.

**Drawing conventions** (stated in every prompt's legend)

- A filled dot marks a joint. Pipes that cross without a dot are not connected.
- A filled bowtie is a closed valve; a hollow bowtie is open.
- The source is a labelled tank symbol; fixtures are labelled circles.

The crossing rule is the planned failure mode: a model that traces water through a crossing gets the set wrong. Test this in the pilot before building the story around it.

**Question template**

> Water enters at SOURCE. Closed valves block flow. Which fixtures receive water? Reply with your reasoning, then a final line in the form `ANSWER: F2, F5` or `ANSWER: NONE`.

**Answer engine**

```python
def answer(scene: dict, question: str) -> list[str]:
    G = graph_from_scene(scene)                      # nodes + edges from scene JSON
    closed = [tuple(v["edge"]) for v in scene["valves"] if v["closed"]]
    G.remove_edges_from(closed)
    reach = nx.node_connected_component(G, scene["source"])
    return sorted(label for label, node in scene["fixtures"].items() if node in reach)
```

Scoring is an exact set match (1 or 0). Jaccard overlap is logged as well, for error analysis only.

**Scene JSON (abridged)**

```json
{
  "grid": [7, 7],
  "nodes": {"n0": [0, 3], "n1": [1, 3], "...": []},
  "edges": [["n0", "n1"], ["n1", "n2"]],
  "overpasses": [{"from": "n4", "to": "n9", "crosses": [["n6", "n7"]]}],
  "source": "n0",
  "fixtures": {"F1": "n12", "F2": "n20"},
  "valves": [{"label": "V1", "edge": ["n1", "n2"], "closed": true}]
}
```

**Stretch question types**, added only once the MVP runs end to end:

| Type | Question | Answer engine |
| --- | --- | --- |
| Leak isolation | Which smallest set of valves isolates a leak on pipe P7? | Brute force over valve subsets with `networkx` |
| Pressure | Which fixture has the lowest pressure? | WNTR hydraulic solve (EPANET) |

## Difficulty parameter space

The search runs over three dials, each normalised to \[0, 1\]. Everything else varies randomly per seed but is not searched.

| Dial | What it controls | Range (natural units) | Type | Capability it stresses |
| --- | --- | --- | --- | --- |
| `n_pipes` | Pipe segments in the network | 8 – 80 | int | Tracing long, branching paths |
| `crossing_rate` | Overpass pipes per pipe, crossing without joining | 0.0 – 0.6 | float | Telling a joint from a crossing |
| `degradation` | Photo-style damage: blur, glare, perspective, JPEG | 0.0 – 1.0 | float | Reading under real-camera conditions |

**Encoding.** The search works on x = (value − low) / (high − low), a point in the unit cube. `n_pipes` is rounded after mapping back to natural units, and the rounded value is what gets logged.

**Degradation mapping**, with d = `degradation`:

- Gaussian blur, sigma = 2.5 · d px
- Glare: a radial white highlight at a seeded position, alpha = 0.6 · d
- Perspective warp: each corner shifted up to 8% · d of the image size
- JPEG round trip at quality 95 − 60 · d

Implement these with OpenCV and PIL directly, driven by the task's `rng`. Library augmenters such as albumentations keep their own random state, which breaks hash-identical rebuilds.

**Unsearched variation** (randomised per seed and logged in each task's JSON):

- Layout and fixture count (derived from the spanning tree)
- Closed-valve share, 20–40%
- Label font, one of three bundled fonts
- Line width, 2–4 px, and paper tint

Logging these lets you test later whether any of them also moves accuracy.

**Pilot before searching.** Run 5 tasks at the all-easy corner (x = 0, 0, 0) and 5 at the all-hard corner (x = 1, 1, 1) for each model. If a model scores below 80% at the easy corner or above 20% at the hard corner, widen the ranges first. A search over a flat region finds no frontier.

## Evaluation harness

The harness sends each task to a model once, caches the raw response forever, and scores it against the code-computed answer. Judges can rerun everything from the cache with no API key.

**Client.** OpenRouter's OpenAI-compatible endpoint (`https://openrouter.ai/api/v1/chat/completions`) via `httpx`. The model IDs `anthropic/claude-haiku-5.5` and `openai/gpt-6-luna` are the ones in `config.yaml` and the recorded runs ([decisions.md](decisions.md)).

**Providers.** One client interface with three backends: OpenRouter (default), the Anthropic API for Claude and the OpenAI API. Each model in `config.yaml` names its `provider`. Codex (`openai/gpt-5.3-codex`) goes through OpenRouter, because the OpenAI chat endpoint rejects it ([decisions.md](decisions.md)). The provider goes into the cache key, because the same model can answer differently through different routes.

**Fixed settings**, stored in `config.yaml` and hashed into every cache key:

- `temperature: 0`, `max_tokens: 6000`
- Image sent as a base64 PNG data URL at 1024 px on the long side
- One system prompt holding the legend from section 3, versioned as `prompt_version: v1`

**Answer parsing**

```python
ANSWER_RE = re.compile(r"ANSWER:\s*(NONE|F\d+(?:\s*,\s*F\d+)*)\s*$", re.I | re.M)

def parse(text: str) -> list[str] | None:
    m = ANSWER_RE.findall(text)
    if not m:
        return None                          # counted wrong, logged as parse_fail
    last = m[-1].upper()
    return [] if last == "NONE" else sorted({s.strip() for s in last.split(",")})
```

Parse failures count as wrong but are reported separately. A model that can't follow the format is a different finding from one that misreads the drawing.

**Response cache** (SQLite, `cache/responses.db`)

```sql
CREATE TABLE responses (
  key          TEXT PRIMARY KEY,   -- sha256 of the request (below)
  model        TEXT NOT NULL,
  task_id      TEXT NOT NULL,
  response     TEXT NOT NULL,      -- raw text, never edited
  usage_json   TEXT,               -- prompt/completion tokens, cost
  created_at   TEXT NOT NULL
);
```

```python
def cache_key(model: str, settings: dict, prompt_version: str, image_png: bytes, question: str) -> str:
    h = hashlib.sha256()
    for part in (model, json.dumps(settings, sort_keys=True), prompt_version,
                 hashlib.sha256(image_png).hexdigest(), question):
        h.update(part.encode()); h.update(b"\x00")
    return h.hexdigest()
```

**Run modes**

| Mode | On cache hit | On cache miss | Used for |
| --- | --- | --- | --- |
| `record` | Return cached | Call API, store | Your runs during the build |
| `replay` | Return cached | Fail loudly | Judges, CI, Docker default |
| `live` | Call API anyway | Call API | Checking drift, never for reported numbers |

**Reliability.** `asyncio` with a semaphore of 3 concurrent calls, and up to 8 retries with exponential backoff on 429 and 5xx. Each call's tokens and cost go to the cache row. `max_calls` and `max_usd` in the config stop a `Client` when either is reached. Each stage makes one `Client` per model. The cap is checked before each backend call and cache hits do not count. `tests/test_client.py` checks that `max_calls: 2` makes 2 backend calls and `max_usd: 1.0` at 0.5 per call makes 2.

**Blind baseline.** The same question is sent once per task with the image replaced by a blank image of the same size. Accuracy there should be near zero; if it isn't, the question leaks the answer.

## Frontier search

Pointbreak fits a logistic model of P(correct) over the three dials and samples new settings where that model is least certain about the 50% boundary. That puts about 170 calls per model where they teach the most.

### Model

For one model, with x the normalised dial vector:

```latex
P(y = 1 \mid x) = \sigma\left(\beta_0 + \beta_{\text{pipes}}\, x_{\text{pipes}} + \beta_{\text{cross}}\, x_{\text{cross}} + \beta_{\text{degr}}\, x_{\text{degr}}\right)
```

The frontier is the surface where the linear predictor equals 0. Holding the other dials fixed, the pointbreak along dial k is:

```latex
x_k^{*} = -\frac{\beta_0 + \sum_{j \ne k} \beta_j\, x_j}{\beta_k}
```

Mapped back to natural units, that gives the headline sentence: "Haiku's pointbreak is N pipes under full degradation." N is whatever the fit says; nothing in this doc is a measured result yet.

**Fitting.** `statsmodels.Logit` on all scored calls for that model, which also gives standard errors. If a coefficient's 95% CI includes 0, report "no frontier on this dial within the tested range" instead of a threshold.

**Uncertainty.** Resample the calls with replacement 1,000 times, refit, and take the 2.5th and 97.5th percentiles of x\* (the parametric bootstrap is a fallback if a resample fails to converge). Binned accuracies on plots use Wilson 95% intervals.

### Adaptive sampling loop

| Round | Points | How they are chosen |
| --- | --- | --- |
| 0 | 48 | Scrambled Sobol sequence over the unit cube, fixed seed |
| 1–4 | 24 each | Highest acquisition score among 4,096 Sobol candidates, at least 0.1 apart |
| Holdout | 24 | Uniform random, never used for fitting |

One task per point. That is 144 fitting calls plus 24 holdout calls per model.

**Acquisition score.** For a candidate x, with p̂ the current fit and ŝ the spread of predictions across 200 bootstrap refits:

```latex
a(x) = \hat{p}(x)\,\bigl(1 - \hat{p}(x)\bigr) + \lambda\, \hat{s}(x), \qquad \lambda = 1
```

The first term pulls points toward the 50% boundary; the second pulls them toward regions the fit is unsure about.

```python
def next_batch(fit_boot, k=24, min_dist=0.1, seed=0):
    cand = qmc.Sobol(d=3, scramble=True, seed=seed).random(4096)
    preds = np.stack([m.predict(add_const(cand)) for m in fit_boot])   # (200, 4096)
    p, s = preds.mean(0), preds.std(0)
    score = p * (1 - p) + 1.0 * s
    chosen = []
    for i in np.argsort(-score):
        if all(np.linalg.norm(cand[i] - cand[j]) >= min_dist for j in chosen):
            chosen.append(i)
        if len(chosen) == k:
            break
    return cand[chosen]
```

**Stop rule.** Stop early when the 95% CI of the `n_pipes` pointbreak is narrower than 0.15 (about 11 pipes) at both degradation 0 and 1, with crossing\_rate fixed at 0.3. Otherwise stop when the round budget runs out.

**Why not Optuna.** Optuna optimises a single objective. This problem is about shrinking uncertainty around a boundary, which is active learning. The loop above is about 40 lines, fully deterministic and easy to explain on a slide. Keep Optuna out unless a teammate already knows it well.

### Checking the fit

- **Holdout calibration:** Brier score on the 24 holdout calls, and a 4-bin reliability plot with Wilson intervals.
- **Interaction test:** add `x_pipes · x_degr` and keep it if a likelihood-ratio test gives p < 0.05. `search/interact.py` writes [reports/interaction.json](../reports/interaction.json). Haiku (p 0.85) and Luna (p 0.55) keep no interaction term.
- **Cross-model IRT (stretch):** fit a 2-parameter IRT model on the final benchmark items to get per-item difficulty. `search/irt.py` is a numpy and scipy fit, not `py-irt`, and was not run on real data: no benchmark task id appears in `runs/main/*/calls.parquet`, which `run` reads ([decisions.md](decisions.md)).

### Model forms

`report/forms.py` compares three forms on the same search rows: additive (the current fit), pairwise interaction (the three dial products) and a restricted cubic spline per dial (knots 0.1, 0.5, 0.9 on the unit scale). Each form is scored on held-out rows: the shared holdout plus the run's own holdout, pooled. A paired bootstrap gives the Brier difference from additive with a 95% interval. Two comparisons per model are made without correction, so one flag is weak evidence. The result is [reports/model_forms.json](../reports/model_forms.json). `report/compare.py` puts the primary fit, shared-holdout accuracy and Brier, the envelope and the cost of each alias in one table: [reports/comparison.json](../reports/comparison.json).

### Headline figures

1. Accuracy against `n_pipes`, two panels (clean and fully degraded), both models: Wilson-binned points, fitted curves, a dashed 50% line and each pointbreak marked with its CI.
2. The 50% contour in the `n_pipes` × `degradation` plane at crossing\_rate 0.3, one line per model.
3. The holdout reliability plot.

## Partner tools: Claude API, Codex API, ElevenLabs, Firecrawl

The Claude and Codex APIs strengthen the science. Firecrawl and Claude together add a real-user phrasing test, and ElevenLabs helps the demo.

| Tool | Role in Pointbreak | Rubric it helps | Priority |
| --- | --- | --- | --- |
| Claude API | Direct backend for Claude models; writes plain-English summaries of each failure class | Validity, communication | MVP |
| Codex API | Code arm of the perception-vs-reasoning ablation | Original approach, validity | MVP |
| ElevenLabs | Voiceover for the 2–3 min demo video | Communication | Sun |
| Firecrawl | Crawls real plumbing questions so Claude can extract how people actually phrase them | Impact, variation | Sat |

### Perception vs reasoning ablation (Claude API + Codex API)

A wrong answer could mean the model misread the drawing or reasoned badly about what it read. Three arms on the same 30 Frontier-tier tasks separate the two:

| Arm | Input | Solver | What it isolates |
| --- | --- | --- | --- |
| Vision | Rendered image | Haiku, Luna | The full task, as in the search |
| Text | Scene JSON, no image | Haiku, Luna | Reasoning alone, with perception removed |
| Code | Scene JSON, no image | Codex writes `networkx` code; we run it | Upper bound with a tool |

If the text and code arms score near 100% while the vision arm sits near 50%, the failures are perceptual. That sentence is the key finding for the README's "why the models failed" heading.

**Running Codex's code safely.** Execute it in a throwaway Docker container with no network, a 10-second timeout, a 512 MB memory cap and only `networkx` installed. Its printed output goes through the same answer parser. Cache Codex's code like any other response, so the arm replays offline.

### Deterministic failure attribution

Every wrong answer is checked against "what if" answers computed by the answer engine, with no model involved:

| Hypothesis | Alternative answer computed by | Failure class |
| --- | --- | --- |
| Crossings read as joints | Add an edge at every overpass crossing | `crossing_as_joint` |
| Closed valves read as open | Ignore valve states | `valve_ignored` |
| One valve misread | Flip each valve in turn | `valve_misread` |
| Fixture missed or invented | Set difference of one label | `label_error` |

A wrong answer that matches exactly one alternative gets that class; anything else is `other`. This turns "models fail on crossings" from a guess into a count.

**Where Claude comes in.** For each failure class, the Claude API reads the models' reasoning text for up to 10 examples and writes a 3-sentence summary of what went wrong. These summaries are labelled as model-written in the README, and a teammate checks 10 of them against the images. The classes themselves stay model-free.

**Claude backend.** The harness can call Claude models through the Anthropic API directly instead of OpenRouter (section 5). Use whichever route the dashboard specifies for scored runs, and record the route in every cache row.

### Demo voiceover (ElevenLabs)

Write the 2–3 minute script on Sunday morning, generate the narration with ElevenLabs text-to-speech, and lay it over the screen recording with `ffmpeg`. Re-recording a line costs seconds instead of a retake. Keep the script's numbers in sync with `reports/` by generating it from a template that reads them.

### Real-user phrasing test (Firecrawl + Claude API)

Every task so far uses one tidy template, but real users ask messily. This test measures whether a model's accuracy drops when the question sounds like a person instead of a benchmark.

1. **Crawl (Firecrawl).** Collect 50–100 plumbing questions from DIY Stack Exchange (Home Improvement). Its content is CC BY-SA, so store each question's URL in `phrasing/sources.jsonl` for attribution. Save the raw pages with their crawl date in `phrasing/raw/`, so extraction replays offline.
2. **Extract (Claude API).** Claude reads the crawled questions and returns phrasing *patterns* as JSON, not rewritten questions: casual tone, missing context, pronouns for parts, everyday fixture names, multi-part questions. A teammate turns these into 8–10 slotted templates (`{valve}`, `{fixture_name}`) and checks that none copies a source sentence.
3. **Name.** For the 30 ablation tasks (the 20 Frontier tasks plus 10 twins), keep the benchmark image with bare labels and name fixtures in the casual question, such as `F3 (Kitchen sink)`. Names come from a fixed list of 12, assigned by seed. They are not drawn on the image, because the renderer cannot place long labels in dense scenes ([decisions.md](decisions.md)).
4. **Ask both ways.** Each image is asked once with the formal template and once with a seeded real-user template. Both keep the same system-prompt legend and end with the same fixed answer-format line, so only the wording changes.
5. **Test.** Each model's paired results go into a McNemar test. Report the accuracy gap with its 95% CI and p-value. Per-template gaps are reported too, flagged as exploratory because each template covers few tasks.

| Version | Question (both end with the same answer-format line) |
| --- | --- |
| Formal | Water enters at SOURCE. Closed valves block flow. Which fixtures receive water? |
| Real-user | ok so the filled bowtie ones are shut off — does the kitchen sink still get water, and what else does? |

The real-user line above is an illustrative example written for this doc, not a crawled question.

Either result is a finding. A gap means formal-template benchmarks overstate real-world ability; no gap means the frontier holds up when wording changes. Code lives in `src/pointbreak/phrasing/` (`crawl.py`, `extract.py`, `paired_test.py`).

### Added cost

The text arm adds 60 calls, the code arm 30, the Claude summaries about 10 per model and the phrasing test 120 (30 images, 2 phrasings, 2 models) plus a few Claude extraction calls, roughly 235 in total. [reports/metrics.json](../reports/metrics.json) counts cached calls per alias from the response cache: 619 for Haiku, 636 for Luna, 30 Codex and 4 Claude. `max_calls: 900` and `max_usd: 2` are checked per `Client`, and each stage makes one `Client` per model, so they cap each model in each stage, not the whole run. Only calls that reach the API count. ElevenLabs and Firecrawl are billed on their own accounts.

## Benchmark emission

After the search, Pointbreak emits 60 tasks in three tiers defined by the reference model's fitted P(correct), plus a counterfactual twin for every Frontier task.

| Tier | Rule on the reference model's p̂ | Tasks |
| --- | --- | --- |
| Easy | p̂ ≥ 0.80 | 20 |
| Frontier | 0.35 ≤ p̂ ≤ 0.65 | 20, plus 20 twins |
| Beyond | p̂ ≤ 0.20 | 20 |

The gaps between tiers are deliberate, so no task sits on a tier boundary. Luna is the reference model, because Haiku's fitted accuracy stays above the Beyond cutoff across the tested range; every task also stores the other model's p̂.

**Selection.** Draw candidate dial settings from a Sobol sequence, classify each by p̂, and generate tasks until every tier is full. Candidates that fail validation (section 9) are logged and skipped.

**Counterfactual twins.** For each Frontier task, toggle valves one at a time until the reachable fixture set changes, and keep the first such toggle. The twin differs from its original by one valve symbol. A model that answers both the same way is not reading the valve. Tasks with no answer-changing valve are dropped and logged.

**Reported tasks.** The README shows 10 of them: 3 Easy, 4 Frontier and 3 Beyond, chosen by fixed seed. The table lists no twins.

**Output layout**

```text
benchmark/v1/
  manifest.json
  easy/task_3f9a1c.../{image.png, task.json}
  frontier/task_.../{image.png, task.json, twin/image.png, twin/task.json}
  beyond/task_.../{image.png, task.json}
  rl_export.jsonl          # stretch: prompt, image path, verifier answer per line
```

**task.json**

```json
{
  "task_id": "3f9a1c0e7b2d4a55",
  "family": "pipenet",
  "tier": "frontier",
  "seed": 1844674407370955161,
  "x": [0.42, 0.30, 0.75],
  "params": {"n_pipes": 25, "crossing_rate": 0.18, "degradation": 0.75},
  "question": "Water enters at SOURCE. ...",
  "answer": ["F2", "F5", "F7"],
  "p_hat": {"anthropic/claude-haiku-5.5": 0.51, "openai/gpt-6-luna": 0.63},
  "image_sha256": "...",
  "scene": {"...": "full scene JSON from section 3"}
}
```

The values above are illustrative placeholders.

**manifest.json** records the global seed, the generator's git commit, `config.yaml`'s hash, each model's fitted coefficients and pointbreaks with CIs, and the SHA-256 of every image and task file. Loading the benchmark re-derives each answer from its scene JSON and refuses to load if any answer disagrees.

## Validation and repeatability

Half the score (25% + 25%) rides on this section, so every check below writes evidence to a file the README links to.

### Validators

| Validator | What it checks | On failure | Evidence file |
| --- | --- | --- | --- |
| Answer independence | Answer is recomputed from the scene graph by an independent solver, for v1, v1.1 and v1-extra. Any mismatch or solver error fails the answer or independent stage | Fail the validate stage | `reports/answer_check.json` |
| Trivial-answer guard | 20–80% of fixtures reachable | Resample the scene | `reports/rejections.jsonl` |
| Label legibility | Tesseract finds every F and V label on the clean render (degradation 0). Not used: it is skipped without `tesseract`, which the Docker image leaves out because it gave false alarms ([decisions.md](decisions.md)); label placement is checked by geometry | Reject the task | `reports/rejections.jsonl` |
| Twin validity | Twin's answer differs from the original's | Drop the twin | `reports/rejections.jsonl` |
| Blind baseline | Accuracy with a blank image, 30 tasks per model | Flag if above 10% | `reports/blind_baseline.json` |
| Rebuild hashes | 20 tasks rebuilt from seed have identical image and JSON hashes | Fail CI | `reports/rebuild_check.json` |
| Hand check | 10 tasks traced by a teammate. The sheet has no answer column; `pointbreak handcheck-score` compares it with `reports/hand_check_key.json` | Fix the generator | README section, `reports/hand_check.md` |
| Holdout calibration | Brier score and reliability bins on unseen calls | Report honestly | `reports/calibration.json` |

The rejection log is itself evidence: a factory that throws away bad tasks, and says why, reads as rigorous.

### Determinism checklist

- Pin every dependency with `uv lock`; record Python and library versions in the manifest.
- Bundle the three fonts in `assets/fonts/`; never rely on system fonts.
- Render with Matplotlib's `Agg` backend or PIL only, at a fixed DPI.
- Save PNGs with metadata stripped (`pnginfo=None`) and a fixed compression level.
- No timestamps or absolute paths inside generated files.

### Docker and offline replay

```dockerfile
FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends make libfribidi0 \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir uv
WORKDIR /app
COPY pyproject.toml uv.lock README.md .python-version ./
RUN uv sync --frozen --no-install-project
COPY . .
RUN uv sync --frozen
ENV POINTBREAK_MODE=replay
CMD ["uv", "run", "make", "all"]
```

`make all` runs generate → pilot → evaluate (replay) → fit → emit → validate → mutation → attribute → summarize → ablation → phrasing → truncation → sweeps → interaction → envelope → emit-v11-verify → metrics → forms → compare → evidence → report. `validate` follows `emit` because the answer check reads the written benchmark. The response cache ships with the repo (or as a release asset if it is large), so judges reproduce every number without an API key.

### README headings

Other participants report an organiser format checker with these headings. Use them verbatim until the dashboard says otherwise: Problem statement, How the pipeline works, How the tasks were made hard and why the models failed, Pilot results, Key findings, Hand check, Evaluation settings, Run in Docker, Reused components, Manual interventions, Limitations, Team contribution.

## Repo layout, CLI and config

One Python package, one config file and one CLI. Everything a judge needs runs through `make all`.

### Layout

```text
pointbreak/
  pyproject.toml  uv.lock  Makefile  Dockerfile  config.yaml  README.md
  assets/fonts/                  # 3 bundled fonts
  src/pointbreak/
    families/
      base.py                    # ParamSpec, Task, TaskFamily protocol
      pipenet/
        scene.py                 # spanning tree, valves, overpasses
        render.py                # drawing + degradation
        answer.py                # networkx reachability
        validate.py              # legibility, trivial-answer guard, twins
    seeds.py                     # task_seed()
    harness/
      client.py                  # OpenRouter, retries, budget caps
      cache.py                   # SQLite response cache, record/replay/live
      parse.py                   # ANSWER: line parser
    search/
      fit.py                     # Logit fit, bootstrap, pointbreak x*
      acquire.py                 # Sobol candidates, next_batch()
      loop.py                    # rounds 0-4 + holdout
    emit.py                      # tiers, twins, manifest
    report.py                    # figures + README tables
    cli.py                       # Typer entry point
  tests/
    test_seeds.py  test_answer.py  test_parse.py  test_rebuild.py
  cache/responses.db
  runs/<run_id>/                 # calls.parquet, fits.json, figures/
  benchmark/v1/
  reports/
```

### CLI

| Command | What it does |
| --- | --- |
| `pointbreak sample --family pipenet --x 0.5 0.3 0.8 --n 3` | Generate and save 3 tasks at one setting, for eyeballing |
| `pointbreak pilot --model haiku` | 5 tasks at each corner of the cube; prints corner accuracies |
| `pointbreak search --model haiku --rounds 4` | Rounds 0–4 plus holdout; writes `runs/<run_id>/` |
| `pointbreak fit --run <run_id>` | Refit, bootstrap and print pointbreaks with CIs |
| `pointbreak emit --run <run_id> --reference luna` | Write `benchmark/v1/` with tiers, twins and manifest |
| `pointbreak validate` | Run every validator; write `reports/` |
| `pointbreak report` | Draw figures and fill the README tables |
| `pointbreak rebuild-check --n 20` | Rebuild 20 tasks from seed and compare hashes |

Every command takes `--mode record|replay|live` and reads `config.yaml`.

### config.yaml

Excerpt; the full file is [config.yaml](../config.yaml).

```yaml
global_seed: 20261206
family: pipenet
prompt_version: v1
models:
  haiku: {id: anthropic/claude-haiku-5.5, provider: openrouter, role: vision}
  luna: {id: openai/gpt-6-luna, provider: openrouter, role: vision}
  codex: {id: openai/gpt-5.3-codex, provider: openrouter, role: code}
  claude: {id: claude-haiku-5-5, provider: anthropic, role: text}
settings:
  temperature: 0
  max_tokens: 6000
  image_long_side: 1024
params:
  n_pipes:       {low: 8,   high: 80,  kind: int}
  crossing_rate: {low: 0.0, high: 0.6, kind: float}
  degradation:   {low: 0.0, high: 1.0, kind: float}
search:
  round0_points: 48
  rounds: 4
  points_per_round: 24
  holdout_points: 24
  candidates: 4096
  min_dist: 0.1
  bootstrap: 1000
  lambda: 1.0
budget:
  max_calls: 900
  max_usd: 2
harness:
  concurrency: 3
  max_retries: 8
```

**Libraries:** `networkx`, `numpy`, `scipy` (Sobol), `statsmodels`, `pillow`, `opencv-python-headless`, `matplotlib`, `pytesseract`, `httpx`, `typer`, `pydantic`, `pandas` + `pyarrow`, `pytest`.

## Build plan to 6 Dec

You have about three and a half days, so the plan front-loads the end-to-end path and submits by 8 PM on 6 Dec, leaving about four hours of buffer before the 11:55 PM IST deadline.

**Roles** (put names in; one person can hold two):

| Role | Owns | Sections |
| --- | --- | --- |
| ML lead | Frontier fit, acquisition loop, figures | 6, 7, 8 |
| Generator | Scene, rendering, degradation, validators | 3, 4, 9 |
| Harness | OpenRouter client, cache, Docker, CI | 5, 7, 9, 10 |
| Story | README, deck, demo video, hand check | 7, 9, 12 |

### Thu 3 Dec, evening: skeleton

- [ ] Repo, `uv` project, Typer CLI stub, `config.yaml` (Harness)
- [ ] `task_seed()` and `test_seeds.py` (ML lead)
- [ ] Spanning-tree scene, valves, answer engine and `test_answer.py` (Generator)
- [ ] One test call to each model ID through OpenRouter (Harness)

### Fri 4 Dec: one task end to end

- [ ] Clean renderer with the drawing conventions, then overpasses (Generator)
- [ ] Degradation pipeline driven by `rng` (Generator)
- [ ] Cache, record/replay modes, parser and `test_parse.py` (Harness)
- [ ] `pointbreak sample` images reviewed by the whole team (all)
- [ ] Pilot: 10 calls per model at the cube corners; adjust ranges if flat (ML lead)
- [ ] Logit fit, bootstrap and pointbreak on pilot data, even if noisy (ML lead)

### Sat 5 Dec: the search

- [ ] Round 0 + rounds 1–4 + holdout for both models, about 340 calls (ML lead)
- [ ] Validators and the rejection log; label legibility via Tesseract (Generator)
- [ ] Blind baseline, 30 tasks per model (Harness)
- [ ] Figures 1–3 (ML lead)
- [ ] `emit`: tiers, twins, manifest (ML lead + Generator)
- [ ] Hand check of 10 tasks (Story)

### Sun 6 Dec: ship

- [ ] Dockerfile, `make all` in replay mode on a clean machine (Harness)
- [ ] `rebuild-check` passes on 20 tasks (Harness)
- [ ] README under the required headings, with real numbers only (Story)
- [ ] Deck from the organiser's 11-slide template, with the rubric mapping on one slide (Story)
- [ ] Demo video, 2–3 min: generate a task, show the twin, show the frontier plot (Story)
- [ ] Submit on the dashboard by 8 PM IST (all)

### Partner-tool tasks (section 7)

- [ ] Sat: deterministic failure attribution in `report.py` (ML lead)
- [ ] Sat: text arm and Codex code arm on the 20 Frontier tasks plus 10 twins, with the sandbox runner (Harness)
- [ ] Sun morning: Claude-written failure-class summaries, 10 hand-checked (Story)
- [ ] Sun: demo script from a template, ElevenLabs narration, `ffmpeg` mux (Story)
- [ ] Sat: Firecrawl crawl, Claude pattern extraction, phrasing test on the 20 Frontier tasks plus 10 twins (Generator + Harness)

**Cut list**, in order, if Saturday slips: the interaction test, the second figure, the Claude summaries, the phrasing test, twins (keep 5 instead of 20), then the second model. Keep the text and code arms: they carry the key finding.

## Budget, risks and open questions

The plan budgeted about 420 model calls for the pilot, search, holdout and blind baseline. [reports/metrics.json](../reports/metrics.json) counts 619 Haiku and 636 Luna calls, plus 30 Codex and 4 Claude, from the response cache. The cache keeps calls from the discarded first run over 8 to 48 pipes, so the count is above the planned budget. The caps in `budget` apply to each model in each stage, not to this total. The biggest risk is a flat accuracy curve, and the 10-call pilot catches it on day two.

### Call budget

| Stage | Calls per model | Both models |
| --- | --- | --- |
| Pilot (corners) | 10 | 20 |
| Search rounds 0–4 | 144 | 288 |
| Holdout | 24 | 48 |
| Blind baseline | 30 | 60 |
| **Total** | **208** | **416** |
| **Recorded (metrics.json, Haiku / Luna)** | **619 / 636** | **1,255** |

The shipped run in `runs/main` holds 168 calls per model. The recorded counts are higher because the cache keeps calls from the discarded first run over 8 to 48 pipes and from later runs.

`max_calls: 900` leaves room for smoke tests and one rerun. Estimate cost before the first run as calls × (input tokens × input price + output tokens × output price), using each model's OpenRouter price page. Budget roughly 1,000–1,600 input tokens per call for the image plus prompt, and up to 6000 output tokens.

### Risks

| Risk | Likelihood | Mitigation |
| --- | --- | --- |
| Accuracy is flat across the cube (always high or always low) | Medium | Pilot at the corners on Fri; widen `n_pipes` up to 80 or lower the easy end |
| Model IDs or API access differ for the India edition | Medium | Test call on Thu night; the harness takes any OpenRouter model ID from config |
| The crossing failure mode doesn't show up | Medium | Report what the data shows; the frontier on `n_pipes` and `degradation` still stands |
| Rendering is not hash-identical across machines | Medium | Bundled fonts, no system fonts, PNG metadata stripped, rebuild check inside Docker |
| Logistic fit is poor (curve not sigmoid-shaped) | Low | Holdout Brier score exposes it; add the interaction term or fit per degradation bin |
| Rate limits slow the search on Saturday | Medium | Concurrency 3, backoff, start the search by Saturday noon |
| Overpass routing eats the schedule | Medium | Ship with crossing\_rate fixed at 0 first; add overpasses only after end-to-end works |

### Open questions

Answered on 3 Dec 2026 from the submission form and organiser guide (details in [decisions.md](decisions.md)):

- Team size: 1 to 4, solo allowed.
- Deck and video: both required. The deck is a PDF up to 5 MB, built from the organiser's 11-slide template.
- Model IDs: not mandated for Track 2. Every model and tool used must be declared in the technical explanation.
- Credits: model access is "within event usage limits". Whether it comes through OpenRouter is still open.

Still open:

- Is a Track 2 format checker mandatory, and how many reported tasks does it expect (10 is assumed)?

## Second family: circuit

A `circuit` task shows a DC schematic with one battery, wires, switches and lamps, and asks which lamps light. It implements the same `TaskFamily` interface as pipenet, so the harness, frontier search, emitter and validators run on it with `--config config.circuit.yaml`. Code is in `src/pointbreak/families/circuit/`. Three samples are in `docs/media/circuit/` (`easy.png`, `mid.png`, `hard.png`).

**Dials.** The search code keys its dials on the pipenet names, so the circuit config reuses them.

| Dial | Meaning in `circuit` | Range in `config.circuit.yaml` |
| --- | --- | --- |
| `n_pipes` | components: lamps plus switches (the battery is extra) | 6 to 36 |
| `crossing_rate` | non-joining crossings per component, so `round(rate * n_pipes)` crossings | 0.0 to 0.4 |
| `degradation` | the pipenet `degrade` function, unchanged | 0.0 to 1.0 |

**Scene JSON.** Nodes sit on integer lattice points. Every edge is a straight horizontal or vertical run. Components sit on edges of length one. The key names `fixtures` and `valves` are kept so `build_task` flips, twins and the other generic code work unchanged.

```json
{
  "grid": [2, 2],
  "nodes": {"n0": [0, 0], "n1": [1, 0], "n2": [0, 1], "n3": [1, 1]},
  "edges": [["n0", "n1"], ["n1", "n3"], ["n2", "n3"], ["n0", "n2"]],
  "battery": ["n0", "n1"],
  "fixtures": {"L1": ["n1", "n3"]},
  "valves": [{"label": "S1", "edge": ["n2", "n3"], "closed": true}],
  "style": {"font": 0, "line_width": 3, "tint": [250, 246, 238], "closed_share": 1.0}
}
```

`fixtures` are lamps (label to edge) and `valves` are switches. A crossing is not stored. It is where a horizontal and a vertical edge meet at a lattice point that is a node of neither, so the scene is already the true netlist and nothing connects there.

**Lighting rule.** Wires and closed switches have zero resistance, open switches are open circuits, every lamp has the same positive resistance, and the battery is an ideal source. Lamps are not polarised.

1. Merge every set of nodes joined by wires and closed switches into one net.
2. Build the net graph: the battery is an edge between its two nets, each lamp is an edge between its two nets.
3. If the battery's two nets are the same net, the battery is shorted and no lamp lights.
4. A lamp whose two terminals sit in the same net is bypassed by a wire or closed switch and stays dark.
5. Any other lamp lights exactly when it lies on a simple loop through the battery. The code tests this as "the lamp is in the same biconnected block as the battery edge" (`networkx.biconnected_components`).

So series lamps light together or not at all, a parallel branch lights while its own path is complete, and a lamp on a dead end or behind an open switch is dark. The rule is topological. For equal lamps it can disagree with a real circuit in one case, a balanced bridge, where the bridge lamp is on a loop but carries no current. `answer.currents` solves the network (nodal analysis), and the sampler and `validate` reject any scene where a lit lamp carries zero current, so rule and physics agree on every shipped task.

**Question template**

> The battery pushes current around the circuit. Wires and closed switches conduct, open switches do not. A lamp lights when current flows through it, so a lamp that a wire or closed switch bypasses stays dark. Which lamps light? Reply with your reasoning, then a final line in the form `ANSWER: L2, L5` or `ANSWER: NONE`.

`harness.parse` accepts `L` labels as well as `F` labels. Scoring is the same exact set match.

**Drawing conventions** (stated in the system prompt)

- A filled dot marks a junction of three or more wires. A hop (small arc) on one wire marks a crossing with no connection and no dot.
- A lamp is a circle with a cross. The battery is a long and a short plate, labelled BAT.
- A switch is two small hollow rings. Closed: a thick bar joins the rings. Open: a raised lever ends short of the second ring. The open lever's space is reserved in both states, so flipping a switch for a twin never moves a label.

**Scene generation and guards**

1. Pick lattice holes for the crossings and a random spanning tree plus extra loop edges on the rest. Add a straight wire through each hole in both directions, so the two wires cross there. Keep the 2-core (no dead ends) and trim it until it has just enough length-one edges.
2. Put the battery, lamps L1…Lk and switches S1…Sm on random length-one edges. Labels are assigned in random order, so numbers carry no positional hint. Close 50 to 85% of the switches.
3. Reject a draft, and redraw switch states or topology, when any of these hold. Each rejection is logged by kind.
   - `trivial_answer`: fewer than 20% or more than 80% of lamps light. `validate` reads the bounds from `validators.reach_min` and `reach_max`.
   - `switch_independent`: the answer equals the all-switches-closed answer, or no single switch flip changes it (so no twin exists).
   - `crossing_independent`: the scene has crossings and the answer is unchanged when every crossing is treated as a junction (the `crossing_as_joint` misreading).
   - `ambiguous`: a lit lamp carries no current (balanced bridge).
   - `illegible`: label geometry fails, see below.

**Label legibility** is checked by geometry, with no OCR. Labels use a font sized at 3% of the image's long side. Each must lie inside the image, clear of every wire, component, junction dot and hop by the line width plus 2 px, clear of other labels, and nearer to its own component than to any other.

**Run paths.** The family picks the paths. Circuit search, fit and emit write `runs/circuit`, read `benchmark/circuit-v1`, and the pilot writes `reports/pilot.circuit.json`. Pipenet paths (`runs/main`, `benchmark/v1`, `reports/pilot.json`) do not change. Circuit runs add a `family` column to `calls.parquet`. A file with no column counts as pipenet. `run_search` refuses rows from another family, and `emit` checks that family before it reads fits. Reach bounds and image size come from the config passed in. Limits: `fit_dir` with an explicit `--run` and the `validate` command do not check the family yet.

**Not yet ported.** The pipenet-specific modules `attribution.classify`, `checks.mutation`, `phrasing.templates`, `ablation` (text and code arms) and `checks.handcheck` read pipenet scene keys or wording and still need circuit versions before those stages run on this family.
