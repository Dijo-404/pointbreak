import json
from pathlib import Path

import numpy as np
import pytest

from pointbreak.checks import mutation
from pointbreak.config import load_config
from pointbreak.families.pipenet import answer, scene
from pointbreak.families.pipenet.prompt import FORMAL_QUESTION
from pointbreak.families.pipenet.schema import Scene

CONFIG = Path(__file__).resolve().parents[1] / "config.yaml"
FIXTURES = ("scene_basic", "scene_overpass")
NEW_MUTANTS = (
    "near_pipe_ends_joined",
    "first_valve_inverted",
    "label_to_nearest_wrong_fixture",
    "t_junction_as_crossing",
)


@pytest.fixture
def cfg(tmp_path, monkeypatch):
    loaded = load_config(CONFIG)
    monkeypatch.chdir(tmp_path)

    def unavailable(params, rng):
        raise NotImplementedError

    monkeypatch.setattr(scene, "sample_scene", unavailable)
    return loaded


def test_reference_matches_the_answer_engine_on_the_corpus(cfg):
    corpus = mutation.build_corpus(cfg)
    assert len(corpus) == 4
    for item in corpus:
        Scene.model_validate(item)
        assert mutation.reference(item) == answer.answer(item, FORMAL_QUESTION)


def test_every_mutant_is_killed_and_none_is_the_original(cfg):
    report = mutation.run_mutation(cfg)
    assert report["ok"] is True
    assert report["total"] == report["killed"] == len(report["mutants"]) == 12
    assert len({m["name"] for m in report["mutants"]}) == 12
    assert {m["name"] for m in report["mutants"]} == set(mutation.CATEGORIES)
    assert set(NEW_MUTANTS) <= {m["name"] for m in report["mutants"]}
    assert {m["detected_by"] for m in report["mutants"]} == {"differential"}


@pytest.mark.parametrize("name", ["first_closed_valve_only", "search_from_neighbour"])
def test_the_hand_built_scenes_are_needed(cfg, load_scene, name):
    mutant = mutation.MUTANTS[name]
    corpus = mutation.build_corpus(cfg)
    fixtures = [load_scene(n) for n in FIXTURES]
    assert all(mutant(s, FORMAL_QUESTION) == mutation.reference(s) for s in fixtures)
    assert any(mutant(s, FORMAL_QUESTION) != mutation.reference(s) for s in corpus)


@pytest.mark.parametrize("name", NEW_MUTANTS)
def test_new_mutants_change_the_answer_of_a_hand_built_scene(cfg, name):
    mutant = mutation.MUTANTS[name]
    assert any(
        mutant(s, FORMAL_QUESTION) != mutation.reference(s) for s in mutation.build_corpus(cfg)
    )


def test_every_mutant_has_a_category_in_the_report(cfg):
    report = mutation.run_mutation(cfg)
    categories = {m["name"]: m["category"] for m in report["mutants"]}
    assert categories["t_junction_as_crossing"] == "ambiguous junction"
    assert categories["first_valve_inverted"] == "wrong valve state"
    assert categories["label_to_nearest_wrong_fixture"] == "label association"
    assert set(categories.values()) >= {"wrong valve state", "label association"}


def test_t_junction_drops_one_branch_of_a_joint():
    item = {
        "edges": [["n0", "n1"], ["n1", "n2"], ["n1", "n3"], ["n2", "n4"]],
    }
    mutation._t_junction_as_crossing(item)
    assert item["edges"] == [["n0", "n1"], ["n1", "n2"], ["n2", "n4"]]


def test_near_pipe_ends_join_only_adjacent_unpiped_nodes():
    item = {
        "nodes": {"n0": [0, 0], "n1": [1, 0], "n2": [1, 1], "n3": [3, 3]},
        "edges": [["n0", "n1"]],
    }
    mutation._near_ends_joined(item)
    assert item["edges"] == [["n0", "n1"], ["n1", "n2"]]


def test_first_valve_inverted_only_touches_v1():
    item = {"valves": [{"label": "V2", "closed": True}, {"label": "V1", "closed": True}]}
    mutation._first_valve_inverted(item)
    assert [v["closed"] for v in item["valves"]] == [True, False]


def test_label_goes_to_the_nearest_other_fixture():
    item = {
        "nodes": {"a": [0, 0], "b": [5, 0], "c": [1, 0]},
        "fixtures": {"F1": "a", "F2": "b", "F3": "c"},
    }
    mutation._label_to_nearest_wrong(item)
    assert item["fixtures"] == {"F1": "c", "F2": "b", "F3": "c"}


def test_mutants_do_not_change_their_input(cfg):
    for item in mutation.build_corpus(cfg):
        before = json.dumps(item, sort_keys=True)
        for mutant in mutation.MUTANTS.values():
            mutant(item, FORMAL_QUESTION)
        assert json.dumps(item, sort_keys=True) == before


def test_fixtures_alone_let_a_mutant_survive(cfg, load_scene, monkeypatch):
    monkeypatch.setattr(mutation, "build_corpus", lambda c: [load_scene(n) for n in FIXTURES])
    report = mutation.run_mutation(cfg)
    survivors = [m for m in report["mutants"] if not m["killed"]]
    assert report["ok"] is False and survivors
    assert all(m["detected_by"] is None for m in survivors)
    assert report["killed"] == report["total"] - len(survivors)


def test_the_twin_detector_catches_a_memorised_answer(cfg, monkeypatch):
    seen = {
        json.dumps(s["nodes"]) + json.dumps(s["edges"]): mutation.reference(s)
        for s in mutation.build_corpus(cfg)
    }

    def memorised(item, question):
        return seen[json.dumps(item["nodes"]) + json.dumps(item["edges"])]

    monkeypatch.setattr(mutation, "MUTANTS", {"memorised": memorised})
    monkeypatch.setattr(mutation, "CATEGORIES", {"memorised": "memory"})
    report = mutation.run_mutation(cfg)
    assert report["mutants"] == [
        {"name": "memorised", "category": "memory", "killed": True, "detected_by": "twin"}
    ]


def test_a_broken_control_fails_the_run(cfg, monkeypatch):
    monkeypatch.setattr(mutation.answer, "answer", lambda item, question: [])
    monkeypatch.setattr(mutation, "MUTANTS", {"none": lambda item, question: []})
    monkeypatch.setattr(mutation, "CATEGORIES", {"none": "trivial answer"})
    assert mutation.run_mutation(cfg)["ok"] is False


def test_report_is_byte_identical(cfg):
    report = mutation.run_mutation(cfg)
    first = Path("reports/mutation.json").read_bytes()
    mutation.run_mutation(cfg)
    assert Path("reports/mutation.json").read_bytes() == first
    assert first.decode() == json.dumps(report, indent=2, sort_keys=True) + "\n"


def test_random_scenes_use_the_midpoint_and_global_seed(monkeypatch):
    cfg = load_config(CONFIG)
    calls = []

    def fake(params, rng):
        calls.append((params, rng.random()))
        return {}

    monkeypatch.setattr(scene, "sample_scene", fake)
    assert len(mutation.build_corpus(cfg)) == 204
    assert calls[0][0] == {"n_pipes": 44, "crossing_rate": 0.3, "degradation": 0.5}
    assert calls[1][1] == np.random.default_rng(cfg.global_seed + 1).random()
