# Deck outline

Status from [decisions.md](decisions.md): a deck is required, the organiser template has 11 slides, and the PDF limit is 5 MB. Copy the template, fill it from this file and export to PDF. Every value below comes from the file named beside it. A value marked "not yet measured" has no source file yet.

## 1. Team, problem and leader

- Team: Pointbreak (Dijo-404, Sakthivel P)
- Team leader: Dijo-404 (confirm before export)
- Problem: visual benchmarks set difficulty by hand and report one accuracy number, so they never say where a model stops working.
- Track 2, Visual Task Factory.

Notes: Say the one-line goal first: find the exact point where each model breaks. The rest of the deck shows how we get that number and why it can be trusted.

## 2. Brief about the idea

- We generate pipe-network images and ask which fixtures receive water.
- The answer is computed from the graph in code, never by a model.
- A search moves three difficulty dials until each model's accuracy crosses 50%.
- The output is a benchmark of 60 tasks in three tiers plus 20 counterfactual twins ([benchmark/v1/manifest.json](../benchmark/v1/manifest.json)).

Notes: A pipe network is a small, checkable world. A valve can be open or closed and an overpass can look like a joint, so the picture is easy to misread but the answer is exact.

## 3. Opportunity

- Method: fit P(correct) against pipe count, crossing rate and degradation, then report the 50% frontier with a 95% interval.
- Haiku breaks at 50 pipes (41 to 59) under full degradation and at 57 (49 to 69) on clean images.
- Luna breaks at 39 pipes (31 to 47) under full degradation and at 51 (42 to 59) on clean images.
- Source: `pointbreaks[].natural` and `natural_ci95` in [runs/main/haiku/fits.json](../runs/main/haiku/fits.json) and [runs/main/luna/fits.json](../runs/main/luna/fits.json). Headline plots: [accuracy.png](../runs/main/figures/accuracy.png), [contour.png](../runs/main/figures/contour.png).

Notes: One plot names each model's pointbreak. The intervals overlap between models and between clean and degraded images, so say that plainly. Pipe count is the dial with a clear effect.

## 4. Feature list

- Crossing failure mode: not shown. The crossing and degradation coefficient intervals include zero for both models. Luna has 5 failures consistent with crossing-as-joint, Haiku has 0 ([reports/attribution.json](../reports/attribution.json)).
- Ablation on 30 tasks (20 Frontier plus 10 twins): vision 0.60 (Haiku) and 0.63 (Luna), text 0.47 and 0.77, code (Codex) 1.00 ([reports/ablation.json](../reports/ablation.json)).
- Counterfactual twins: one valve flip changes the answer.
- Real-user phrasing test: casual wording on the same 30 tasks gives no significant gap, p 0.77 (Haiku) and 1.0 (Luna) ([reports/phrasing.json](../reports/phrasing.json)).

Notes: Report the crossing result as the data shows it. The code arm solves all 30 tasks, so the answers are well defined and the failures are in reading the image.

## 5. Process flow

- Generator builds a scene and its answer.
- Harness queries a model through a cache.
- Search fits the logistic curve and picks the next settings.
- Emitter bins tasks into tiers and builds twins.
- Validators and report close the loop.

Notes: The search sends new settings back to the generator until the interval is narrow or the budget ends. Show the loop as one arrow.

## 6. Wireframes

- One rendered task from `benchmark/v1/frontier/` ([example](../benchmark/v1/frontier)).
- Source and fixtures, valves drawn open or closed, one overpass.
- The question: which fixtures receive water?

Notes: Point at an overpass and say it is not a joint. That is the trap.

## 7. Architecture

- Six components: generator, harness, frontier search, emitter, validators, report.
- Family plugins: the harness and search know nothing about pipes.
- Response cache in `cache/responses.db` makes every run replayable offline.
- Partner arms: code sandbox, phrasing crawl, failure summaries, narration.

Notes: Repeatability is the point. A seed rebuilds a task byte for byte ([reports/rebuild_check.json](../reports/rebuild_check.json): 20 of 20).

## 8. Technologies

- Python 3.11, networkx, numpy, scipy, statsmodels, pillow, matplotlib.
- OpenRouter for Haiku, Luna and Codex. Anthropic API for text roles.
- Firecrawl for phrasing, ElevenLabs for narration, Docker for the sandbox and replay.
- Declared in [explanation.md](explanation.md).

Notes: Every model and AI tool is declared, including the Claude Code agents that wrote parts of the repository.

## 9. Estimated cost

- Recorded spend: Haiku $0.99, Luna $1.31, Codex $0.71 ([reports/metrics.json](../reports/metrics.json)).
- 168 calls per model for the search, 30 per ablation arm.
- Replay from the cache costs nothing.

Notes: The Anthropic API returns no cost, so Claude shows $0 in the file. Say that if asked.

## 10. Hackathon requirements

| Criterion | Weight | Evidence | Guide criterion |
| --- | --- | --- | --- |
| Implementation and repeatability | 25% | [rebuild_check](../reports/rebuild_check.json), [test_log](../reports/test_log.txt), [metrics](../reports/metrics.json), Docker replay | Implementation and Repeatability |
| Validity and validation evidence | 25% | [answer_check](../reports/answer_check.json), [blind_baseline](../reports/blind_baseline.json), [mutation](../reports/mutation.json), [calibration](../reports/calibration.json), [hand_check](../reports/hand_check.md) | Validity and Validation Evidence |
| Meaningful variation | 20% | [pilot](../reports/pilot.json), [fits](../runs/main/luna/fits.json), [attribution](../reports/attribution.json), [ablation](../reports/ablation.json) | Task Quality and Novelty |
| Original approach and engineering judgement | 15% | [rejections](../reports/rejections.jsonl), [decisions](decisions.md), [explanation](explanation.md) | Task Quality and Novelty |
| Practical impact and communication | 15% | [README](../README.md), the headline plot, the demo video | Task Quality and Novelty |

Notes: The hand check is a human step and is not done yet. Say so, and do not claim it.

## 11. Closing

- Pointbreak turns "how accurate is the model" into "where does it break".
- Reproduce: `docker build -t pointbreak .` then `docker run --rm pointbreak`.
- Limits: one family, two vision models, wide intervals, parse failures counted as wrong.

Notes: End on the limits. They are in the README and in [explanation.md](explanation.md).
