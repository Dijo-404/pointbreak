# Submission

Everything needed for the Hack2skill form: https://hack2skill.com/event/innodata/dashboard/submissions/6aeb0aaf6808a5c6d6557fd3

Deadline on the form: 06/12/2026 11:55 PM IST. Internal target: submit by 8 PM IST on 6 Dec.

## Form fields

| Field | Required | Value |
| --- | --- | --- |
| Challenges | yes | Visual Task Factory |
| Prototype Brief | yes, 1024 characters | see below |
| Technology Stack being used | yes, 1024 characters | see below |
| GitHub Public Repository Link | yes | https://github.com/Dijo-404/pointbreak |
| Demo Video Link | yes | public video URL, 2 to 3 minutes |
| Upload your solution deck | yes | PDF up to 5 MB, built from the organiser template |

## Prototype Brief (draft, 1001 characters)

Pointbreak finds the difficulty setting where each multimodal model's accuracy falls to 50%, then ships a benchmark calibrated around that point. A code-driven task factory generates pipe-network plans and asks which fixtures receive water when some valves are closed and some pipes cross without joining. Answers come from graph reachability in code, never from a model. Three independent difficulty dials (network size, crossing rate, photo-style degradation) form a search space. Instead of hand-tuned difficulty, an active-learning loop queries each model at adaptively chosen settings, fits a logistic curve and reports each model's 50% frontier with a bootstrap 95% confidence interval. The output is an Easy, Frontier and Beyond benchmark with counterfactual twins (one valve toggled), a perception-versus-reasoning ablation, deterministic failure attribution and a real-user phrasing test. Everything rebuilds from seeds and replays from a response cache in one Docker command with no API key.

## Technology Stack (draft, 836 characters)

Python 3.11, uv, Docker, Make, GitHub Actions. Generator: networkx, numpy, Pillow, OpenCV (degradation), pytesseract (label OCR audit, not in the Docker image). Search and statistics: scipy (Sobol sampling), statsmodels (logistic fit), bootstrap and Wilson intervals, pandas, pyarrow. Evaluation: httpx clients for OpenRouter and Anthropic (OpenAI backend included) with a SQLite response cache (record, replay, live). Models: anthropic/claude-haiku-5.5 and openai/gpt-6-luna evaluated via OpenRouter; Claude API (claude-haiku-5-5) for failure summaries and phrasing extraction; openai/gpt-5.3-codex via OpenRouter for the sandboxed code-arm ablation; Firecrawl for real plumbing questions; ElevenLabs for demo narration. Typer CLI, pydantic config, matplotlib, pytest, ruff. Built with Claude Code agents working from GitHub issues.

Model IDs match `config.yaml`. Add numbers only after they exist in `reports/`.

## Deliverables the guide asks for

| Deliverable | Where it lives |
| --- | --- |
| Runnable source code with setup instructions | `src/pointbreak/`, `README.md`, `docs/docker.md` |
| Sample outputs | `benchmark/v1/`, 10 reported tasks in `README.md` |
| Validation evidence | `reports/` (answer, rebuild, blind baseline, calibration, mutation, metrics, test log), `runs/`, hand check |
| Technical explanation | `docs/explanation.md`, linked from `README.md` |
| Walkthrough demo | video link on the form |

## Deck

The organiser template is an 11-slide Google Slides file: https://docs.google.com/presentation/d/1fXZJ86GvJ-UnR4C7CkeWoTnzNqC7-gznV7efty8Su50/edit?usp=sharing

Slides: 1 team name, problem statement and team leader; 2 brief about the idea; 3 opportunity (how it differs, how it solves the problem, USP); 4 feature list; 5 process flow diagram; 6 wireframes (optional); 7 architecture diagram; 8 technologies; 9 estimated cost (optional); 10 requirements the hackathon asks for; 11 closing. Copy the template, fill it from `docs/deck.md`, export to PDF and check the size is under 5 MB.

## Final checklist

Owner is the person who does the item. Status is as of 5 Dec 2026. A second person must still verify each item marked done.

- [ ] Hand check of 10 tasks traced by a person and recorded in `README.md`. Owner: teammate, not yet assigned. Status: sheet is blinded (no answer column), traced answers empty, 0 of 10. The key is in [reports/hand_check_key.json](../reports/hand_check_key.json) and `pointbreak handcheck-score` scores a filled sheet. The 10 ids are the same as the earlier sheet, which printed the answers, so a blind accuracy claim needs a fresh sample. Evidence: [reports/hand_check.md](../reports/hand_check.md)
- [ ] Check of the model-written failure summaries against the images. Owner: teammate, not yet assigned. Status: checklist written, 30 boxes (10 per failure class), none ticked. Evidence: [reports/summary_check.md](../reports/summary_check.md)
- [x] README headings filled with real numbers only. Owner: Dijo-404. Status: done, second-person number check pending. Evidence: [README.md](../README.md)
- [x] `make all` passes in Docker in replay mode. Owner: Dijo-404. Status: passed from a fresh clone with `--network none` at commit `cb4ed4f` (162 s build, 529 s run, every generated report byte-identical except the test log). Not re-run after the 8 Dec changes. Details: [docker.md](docker.md)
- [x] `rebuild-check` passes on 20 tasks, with matching hashes on host and in the container. Owner: Dijo-404. Evidence: [reports/rebuild_check.json](../reports/rebuild_check.json)
- [x] `docs/explanation.md` declares every model and AI tool used. Owner: Dijo-404. Evidence: [explanation.md](explanation.md)
- [ ] Deck exported to PDF under 5 MB from the organiser template. Owner: Dijo-404. Status: outline written. Evidence: [deck.md](deck.md)
- [x] Live web app deployed at https://pointbreak-five.vercel.app (public pages, sign-in, runs and reports). Owner: Dijo-404. Evidence: [web/README.md](../web/README.md)
- [ ] Demo video recorded and uploaded, and the link opens without sign-in. Owner: Dijo-404. Status: the HyperFrames render and its source are on `main` at `videos/pointbreak-demo/` (render: `videos/pointbreak-demo/renders/video.mp4`), and the README walkthrough is `docs/media/readme/pointbreak.mp4`. It is not uploaded and its link has not been checked without sign-in. Script: [demo/script.md](../demo/script.md)
- [ ] Repository is public and the licence is present. Owner: Dijo-404. Status: the licence is present (MIT, [LICENSE](../LICENSE)) but the repository is private on GitHub as of 5 Dec, and the form needs a public link. Making it public is the owner's decision.
- [ ] Form fields filled, brief and stack within 1024 characters. Owner: Dijo-404. Status: drafts above, team name and size still to enter.
- [ ] Submitted by 8 PM IST on 6 Dec. Owner: Dijo-404. Record the time and the confirmation here.
