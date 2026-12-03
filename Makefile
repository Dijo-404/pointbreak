RUN ?= main
MODELS ?= haiku luna
REFERENCE ?= haiku
PB = uv run pointbreak

.PHONY: all generate evaluate fit validate emit attribute ablation phrasing report test lint

all: generate evaluate fit validate emit attribute ablation phrasing report

generate:
	$(PB) rebuild-check --n 20

evaluate:
	for m in $(MODELS); do $(PB) search --model $$m --run $(RUN); done

fit:
	$(PB) fit --run $(RUN)

validate:
	$(PB) validate --run $(RUN)

emit:
	$(PB) emit --run $(RUN) --reference $(REFERENCE)

attribute:
	$(PB) attribute --run $(RUN)

ablation:
	$(PB) ablation --run $(RUN)

phrasing:
	$(PB) phrasing run --run $(RUN)

report:
	$(PB) report --run $(RUN)

test:
	uv run pytest

lint:
	uv run ruff check .
