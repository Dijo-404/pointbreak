# Agent instructions

Follow [CONTRIBUTING.md](CONTRIBUTING.md). Short version:

- Find work: `gh issue list --state open --no-assignee`.
- Claim: `gh issue edit <n> --add-assignee @me`, then comment `claimed`.
- Scope: edit only the files in the issue's "Owns" list. Contracts live in `docs/contracts.md` and `src/pointbreak/`.
- Design reference: `docs/technical.md`.
- Verify: `uv run ruff check . && uv run pytest`.
- Finish: push a branch, open a PR that starts with `Closes #<n>`.
- Style: no comments unless the why is non-obvious. Short, descriptive names.
