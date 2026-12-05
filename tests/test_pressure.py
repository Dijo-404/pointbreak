import numpy as np
import pytest

pytest.importorskip("wntr")

from pointbreak.families.pipenet.pressure import answer, make_question  # noqa: E402
from pointbreak.families.pipenet.prompt import ANSWER_FORMAT_LINE  # noqa: E402


def scene(nodes, edges, fixtures, valves=(), source="n0"):
    return {
        "nodes": {n: [0, 0] for n in nodes},
        "edges": edges,
        "overpasses": [],
        "source": source,
        "fixtures": fixtures,
        "valves": [{"label": f"V{i}", "edge": e, "closed": c} for i, (e, c) in enumerate(valves)],
    }


def test_chain_lowest_pressure_is_far_end():
    nodes = [f"n{i}" for i in range(6)]
    s = scene(
        nodes,
        [[nodes[i], nodes[i + 1]] for i in range(5)],
        {"F2": "n1", "F1": "n5"},
    )
    assert answer(s, make_question(s, np.random.default_rng(0))) == ["F1"]


def test_closed_pipe_cuts_fixture_off():
    s = scene(
        ["n0", "n1", "n2"],
        [["n0", "n1"], ["n1", "n2"]],
        {"F2": "n1", "F1": "n2"},
        valves=[(["n1", "n2"], True)],
    )
    assert answer(s, make_question(s, np.random.default_rng(0))) == ["F1"]


def test_symmetric_branches_tie():
    s = scene(
        ["n0", "n1", "n2"],
        [["n0", "n1"], ["n0", "n2"]],
        {"F1": "n1", "F2": "n2"},
    )
    assert answer(s, make_question(s, np.random.default_rng(0))) == ["F1", "F2"]


def test_repeated_calls_are_identical():
    s = scene(
        ["n0", "n1", "n2"],
        [["n0", "n1"], ["n1", "n2"]],
        {"F2": "n1", "F1": "n2"},
    )
    assert answer(s, "") == answer(s, "")


def test_question_is_fixed_for_every_seed():
    s = scene(["n0", "n1"], [["n0", "n1"]], {"F1": "n1"})
    texts = {make_question(s, np.random.default_rng(seed)) for seed in range(10)}
    assert texts == {"Which fixture has the lowest pressure? " + ANSWER_FORMAT_LINE}


def test_basic_fixture_runs(load_scene):
    result = answer(load_scene("scene_basic"), "")
    assert result == sorted(result)
    assert result
