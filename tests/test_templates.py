import json
import re
from pathlib import Path

import numpy as np
import pytest

from pointbreak.config import load_config
from pointbreak.families.pipenet.prompt import ANSWER_FORMAT_LINE
from pointbreak.phrasing.templates import Template, copy_check, fill, load_templates

ROOT = Path(__file__).resolve().parents[1]
SEEDS = ROOT / "phrasing" / "templates.json"
SOURCES = [
    "Why does my kitchen sink have no water after closing the valve?",
    "How do I fix a leaking tap?",
    "I shut off the main valve to replace a toilet fill valve and now the shower upstairs "
    "has no pressure at all. Did I miss a valve somewhere?",
    "Which valve under the sink controls the hot water? There are two and neither is labelled.",
    "We just moved in and the washing machine hose keeps dripping. Is there a shutoff for "
    "just the laundry room or do I have to turn off the whole house?",
    "Outdoor spigot still runs after I closed the valve in the basement, what am I missing?",
    "Bathtub faucet only gives a trickle since the plumber was here last week. Could he have "
    "left a valve half closed?",
    "Can I turn off water to the dishwasher without cutting the kitchen sink too?",
]


@pytest.fixture
def named(load_scene):
    scene = load_scene("scene_basic")
    scene["names"] = {"F1": "Kitchen sink", "F2": "Bathtub", "F3": "Washer"}
    return scene


def test_seed_templates_match_the_config():
    templates = load_templates(SEEDS)
    cfg = load_config(ROOT / "config.yaml")
    assert len(templates) == cfg.phrasing.templates
    assert len({t.id for t in templates}) == len(templates)
    for template in templates:
        assert "{valve}" in template.text and "{fixture_name}" in template.text
        assert ANSWER_FORMAT_LINE not in template.text and "ANSWER" not in template.text


def test_seed_templates_never_claim_a_valve_position():
    claim = re.compile(r"\{valve\}\s+(is|was|has been|stays)\b|\b(open|shut|close)\w*\s+\{valve\}")
    for template in load_templates(SEEDS):
        assert not claim.search(template.text.lower()), template.id


def test_seed_templates_ask_for_the_whole_set():
    for template in load_templates(SEEDS):
        assert re.search(r"\b(which|what|all|every|else)\b", template.text.lower()), template.id


def test_fill_is_seeded_and_ends_with_the_answer_format(named):
    for template in load_templates(SEEDS):
        first = fill(template, named, np.random.default_rng(4))
        assert first == fill(template, named, np.random.default_rng(4))
        assert first.endswith(" " + ANSWER_FORMAT_LINE)
        assert "{" not in first.removesuffix(ANSWER_FORMAT_LINE)
        assert any(name in first for name in named["names"].values())
        assert any(v["label"] in first for v in named["valves"])


def test_fill_does_not_depend_on_scene_ordering(named):
    shuffled = {
        **named,
        "valves": named["valves"][::-1],
        "names": dict(reversed(named["names"].items())),
    }
    template = Template("t", "{valve} {fixture_name}")
    for seed in range(20):
        a = fill(template, named, np.random.default_rng(seed))
        assert a == fill(template, shuffled, np.random.default_rng(seed))


@pytest.mark.parametrize("change", [{"names": {}}, {"valves": []}])
def test_fill_rejects_a_scene_without_names_or_valves(named, change):
    with pytest.raises(ValueError):
        fill(Template("t", "{valve} {fixture_name}"), named | change, np.random.default_rng(0))


def test_fill_rejects_a_scene_missing_the_names_key(load_scene):
    scene = load_scene("scene_basic")
    del scene["names"]
    with pytest.raises(ValueError):
        fill(Template("t", "{valve} {fixture_name}"), scene, np.random.default_rng(0))


def test_copy_check_flags_a_six_word_run_in_template_order():
    templates = [
        Template("a", "My sink, has NO water since... the valve broke!"),
        Template("b", "my sink has no water today"),
        Template("c", "no water since the valve broke, help"),
    ]
    sources = ["Help: my sink has no water since the valve broke yesterday"]
    assert copy_check(templates, sources) == ["a", "c"]
    assert copy_check(templates, ["unrelated words entirely here for the check"]) == []
    assert copy_check([Template("d", "too short")], ["too short"]) == []


def test_seed_templates_copy_no_six_word_run_from_the_sources():
    seeds = load_templates(SEEDS)
    assert copy_check(seeds, SOURCES) == []
    copied = Template(seeds[0].id, seeds[0].text + " " + SOURCES[4])
    assert copy_check([copied, *seeds[1:]], SOURCES) == [seeds[0].id]


def test_load_templates_reads_the_given_file(tmp_path):
    path = tmp_path / "t.json"
    path.write_text(json.dumps([{"id": "x", "text": "hi"}]))
    assert load_templates(path) == [Template("x", "hi")]
