# Contributing

Work is split into GitHub issues that can be built in parallel. Each issue owns a fixed set of files and talks to the rest of the code only through the contracts in [docs/contracts.md](docs/contracts.md) and the typed stubs in `src/pointbreak/`.

## Claim an issue

1. Pick an open issue with no assignee. Prefer lower milestones and `p0-mvp`.
2. Assign yourself: `gh issue edit <n> --add-assignee @me`.
3. Comment `claimed` on the issue.
4. Branch from `main`: `git switch -c <area>/<slug>`.

## Rules

- Touch only the files listed under "Owns" in your issue. Tests go in the test files your issue names.
- Do not change `pyproject.toml`, `uv.lock`, `config.yaml`, `config.py`, contract docs or another issue's files. If you need that, comment on your issue and explain.
- Keep every function signature in the stubs. Replace `raise NotImplementedError` with the implementation.
- Develop against the contract. If a neighbour is not merged yet, test with the fixtures in `tests/fixtures/` or with `pointbreak.search.sim`.
- No code comments unless they explain a non-obvious why. Use clear names instead.
- One seed per task. Never use global `random` or NumPy global state.
- Any model call goes through the response cache. No test may need a network or an API key.
- Files and folders get one or two word names.

## Check before you push

```bash
uv sync
uv run ruff check .
uv run pytest
```

## Pull request

- Title: `<area>: <what changed>`. Body starts with `Closes #<n>`.
- Add a one-line `Changelog:` entry in the body. A maintainer folds it into `CHANGELOG.md`. Do not edit `CHANGELOG.md` yourself, it causes conflicts.
- Rebase on `main` and push often. Small commits are better than one large one.
