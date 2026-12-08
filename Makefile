RUN ?= main
MODELS ?= haiku luna
REFERENCE ?= luna
PB = uv run pointbreak

.PHONY: sandbox all emit-extra envelope envelope-extra emit-v11 emit-v11-verify generate pilot evaluate fit emit validate mutation attribute summarize ablation phrasing truncation sweeps interaction forms compare metrics evidence report ocr test lint

all: generate pilot evaluate fit emit validate mutation attribute summarize ablation phrasing truncation sweeps interaction envelope envelope-extra emit-v11-verify metrics forms compare evidence report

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

truncation:
	uv run python scripts/truncation_rerun.py

sweeps:
	uv run python scripts/sweeps.py $(MODELS)

interaction:
	$(PB) interaction --run $(RUN)

forms:
	uv run python -m pointbreak.report.forms

compare:
	uv run python -m pointbreak.report.compare

ocr:
	uv run python scripts/ocr_audit.py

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

envelope-extra:
	uv run python -m pointbreak.report.envelope --run extra --config config.extra.yaml

emit-v11:
	uv run python -m pointbreak.emit.v11 --run $(RUN) --reference $(REFERENCE)

emit-v11-verify:
	uv run python -c "import json, sys; from pathlib import Path; from pointbreak.config import load_config; from pointbreak.emit.v11 import verify; from pointbreak.families import load_family; cfg = load_config(); r = verify(cfg, Path('benchmark/v1.1'), load_family(cfg)); print(json.dumps(r, indent=2, sort_keys=True)); sys.exit(0 if r['ok'] else 1)"
