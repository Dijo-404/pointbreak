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

## Technology Stack (draft, 813 characters)

Python 3.11, uv, Docker, Make, GitHub Actions. Generator: networkx, numpy, Pillow, OpenCV (degradation), pytesseract (legibility check, not used in the final run). Search and statistics: scipy (Sobol sampling), statsmodels (logistic fit), bootstrap and Wilson intervals, pandas, pyarrow. Evaluation: httpx clients for OpenRouter and Anthropic (OpenAI backend included) with a SQLite response cache (record, replay, live). Models: anthropic/claude-haiku-5.5 and openai/gpt-6-luna evaluated via OpenRouter; Claude API (claude-haiku-5-5) for failure summaries and phrasing extraction; openai/gpt-5.3-codex via OpenRouter for the sandboxed code-arm ablation; Firecrawl for real plumbing questions; ElevenLabs for demo narration. Typer CLI, pydantic config, matplotlib, pytest, ruff. Built with Claude Code agents working from GitHub issues.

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

- [ ] Hand check of 10 tasks done and recorded in `README.md`
- [ ] README headings filled with real numbers only
- [ ] `make all` passes in Docker on a clean machine
- [ ] `docs/explanation.md` declares every model and AI tool used
- [ ] Deck exported to PDF under 5 MB
- [ ] Demo video uploaded and the link opens without sign-in
- [ ] Repository is public and the licence is present
- [ ] Form fields filled, brief and stack within 1024 characters
- [ ] Submitted by 8 PM IST on 6 Dec
