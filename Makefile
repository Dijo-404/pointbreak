RUN ?= main
MODELS ?= haiku luna
REFERENCE ?= luna
PB = uv run pointbreak

.PHONY: sandbox all emit-extra envelope emit-v11 generate pilot evaluate fit emit validate mutation attribute summarize ablation phrasing metrics evidence report test lint

all: generate pilot evaluate fit emit validate mutation attribute summarize ablation phrasing metrics evidence report

generate:
	$(PB) rebuild-check --n 20

pilot:
	for m in $(MODELS); do $(PB) pilot $$m; done

evaluate:
	for m in $(MODELS); do $(PB) search $$m --run $(RUN); done

fit:
	$(PB) fit --run $(RUN)

emit:
	$(PB) emit --run $(RUN) --reference $(REFERENCE)

validate:
	$(PB) validate --run $(RUN)

mutation:
	$(PB) mutation

attribute:
	$(PB) attribute --run $(RUN)

summarize:
	$(PB) summarize --run $(RUN)

ablation:
	$(PB) ablation --run $(RUN)

phrasing:
	$(PB) phrasing run --run $(RUN)

metrics:
	$(PB) metrics --run $(RUN)

evidence:
	uv run pytest -v > reports/test_log.txt

report:
	$(PB) report --run $(RUN)

sandbox:
	docker build -t pointbreak-sandbox:v1 -f docker/sandbox.Dockerfile .

test:
	uv run pytest

lint:
	uv run ruff check .

emit-extra:
	uv run --extra hydraulics python -m pointbreak.emit.extra --run $(RUN) --reference $(REFERENCE)

envelope:
	uv run python -m pointbreak.report.envelope --run $(RUN)

emit-v11:
	uv run python -m pointbreak.emit.v11 --run $(RUN) --reference $(REFERENCE)
