import glob, json, sys
from PIL import Image
from pointbreak.config import load_config
from pointbreak.families import load_family
from pointbreak.harness.cache import SqliteCache, cache_key
from pointbreak.harness.image import prepare
from pointbreak.harness.parse import parse, score

cfg = load_config("config.yaml")
system = load_family(cfg).system_prompt
m = cfg.models["luna"]
cache = SqliteCache()
paths = sorted(glob.glob("benchmark/v1/frontier/*/task.json")) + sorted(glob.glob("benchmark/v1/frontier/*/twin/task.json"))
twinned = {p.split("/")[3] for p in paths if "/twin/" in p}
rows = []
for p in paths:
    t = json.load(open(p))
    main = p.split("/")[3]
    is_twin = "/twin/" in p
    png = prepare(Image.open(p.replace("task.json", "image.png")), cfg.settings.image_long_side)
    key = cache_key(m.id, {**cfg.settings.model_dump(), "provider": m.provider}, cfg.prompt_version, png, t["question"])
    r = cache.get(key)
    if r is None:
        continue
    parsed = parse(r.text)
    ok, _ = score(parsed, t["answer"])
    rows.append({"task_id": t["task_id"], "tier": "frontier", "twin_of": main if is_twin else None, "correct": bool(ok),
        "parse_fail": parsed is None, "parsed": sorted(parsed) if parsed is not None else None, "response": r.text,
        "prompt_tokens": r.usage.get("prompt_tokens"), "completion_tokens": r.usage.get("completion_tokens"),
        "cost_usd": r.usage.get("cost"), "latency_ms": None, "error": None})
main = [r for r in rows if not r["twin_of"]]
print(len(rows), len(main), sum(r["correct"] for r in main), sum(r["correct"] for r in rows), sum(r["cost_usd"] or 0 for r in rows), file=sys.stderr)
for r in rows:
    if r["task_id"] in ("90da4ac3337b67d1", "3e414ffa63b2b486", "8c96b44097dc32c8", "7ba141de9051f655"):
        print(r["task_id"], r["correct"], r["parsed"], file=sys.stderr)
json.dump(rows, sys.stdout)
