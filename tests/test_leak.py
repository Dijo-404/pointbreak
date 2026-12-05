import numpy as np
import pytest

from pointbreak.families.pipenet.leak import QUESTION, answer, make_question
from pointbreak.families.pipenet.prompt import ANSWER_FORMAT_LINE


def scene(nodes, edges, valves, source="n0", fixtures=None):
    return {
        "nodes": {n: [0, 0] for n in nodes},
        "edges": edges,
        "overpasses": [],
        "source": source,
        "fixtures": fixtures or {},
        "valves": valves,
    }


def valve(label, edge, closed=False):
    return {"label": label, "edge": edge, "closed": closed}


def line_tie():
    return scene(
        ["n0", "n1", "n2", "n3"],
        [["n0", "n1"], ["n1", "n2"], ["n2", "n3"]],
        [valve("V1", ["n0", "n1"]), valve("V2", ["n1", "n2"])],
    )


def test_tie_breaks_to_smallest_label():
    assert answer(line_tie(), QUESTION.format(u="n2", v="n3")) == ["V1"]


def test_tie_pipe_is_never_named():
    names = {make_question(line_tie(), np.random.default_rng(s)) for s in range(20)}
    assert names == {QUESTION.format(u="n1", v="n2")}
    assert all(text.endswith(ANSWER_FORMAT_LINE) for text in names)


def test_single_valve_isolates():
    s = scene(["n0", "n1", "n2"], [["n0", "n1"], ["n1", "n2"]], [valve("V1", ["n0", "n1"])])
    assert answer(s, QUESTION.format(u="n1", v="n2")) == ["V1"]


def test_already_isolated_pipe_returns_empty():
    s = scene(["n0", "n1", "n2"], [["n0", "n1"], ["n1", "n2"]], [valve("V1", ["n0", "n1"], True)])
    assert answer(s, QUESTION.format(u="n1", v="n2")) == []


def test_two_valves_must_both_close():
    s = scene(
        ["n0", "n1", "n2", "n3"],
        [["n0", "n1"], ["n0", "n2"], ["n1", "n3"], ["n2", "n3"]],
        [valve("V1", ["n0", "n1"]), valve("V2", ["n0", "n2"])],
    )
    assert answer(s, QUESTION.format(u="n1", v="n3")) == ["V1", "V2"]


def test_make_question_is_deterministic_and_unique():
    s = line_tie()
    first = make_question(s, np.random.default_rng(7))
    assert first == make_question(s, np.random.default_rng(7))
    assert answer(s, first) == ["V1"]


def test_valve_cap_raises():
    n = 18
    nodes = [f"n{i}" for i in range(n)]
    edges = [[nodes[i], nodes[i + 1]] for i in range(n - 1)]
    valves = [valve(f"V{i}", e) for i, e in enumerate(edges)]
    with pytest.raises(ValueError):
        answer(scene(nodes, edges, valves), QUESTION.format(u="n0", v="n1"))


@pytest.mark.parametrize("name", ["scene_basic", "scene_overpass"])
def test_fixture_scenes_are_deterministic(load_scene, name):
    s = load_scene(name)
    question = make_question(s, np.random.default_rng(3))
    assert question == make_question(s, np.random.default_rng(3))
    result = answer(s, question)
    assert result == answer(s, question)
    assert result == sorted(result)
