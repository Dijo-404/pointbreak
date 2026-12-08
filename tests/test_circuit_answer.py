import pytest

from pointbreak.families.circuit import answer, crossing, guard
from pointbreak.families.circuit.schema import Scene
from pointbreak.harness.parse import parse, score

LONG = 1024
REACH = (0.2, 0.8)


def build(wires, battery, lamps=(), switches=()):
    parts = [battery, *lamps, *(edge for edge, _ in switches)]
    edges = [*wires, *parts]
    cells = sorted({p for edge in edges for p in edge})

    def name(cell):
        return f"n{cell[0]}{cell[1]}"

    def pair(edge):
        return [name(p) for p in edge]

    scene = {
        "grid": [max(c for c, _ in cells) + 1, max(r for _, r in cells) + 1],
        "nodes": {name(c): list(c) for c in cells},
        "edges": [pair(e) for e in edges],
        "battery": pair(battery),
        "fixtures": {f"L{i + 1}": pair(e) for i, e in enumerate(lamps)},
        "valves": [
            {"label": f"S{i + 1}", "edge": pair(e), "closed": closed}
            for i, (e, closed) in enumerate(switches)
        ],
        "style": {"font": 0, "line_width": 3, "tint": [250, 246, 238], "closed_share": 0.5},
    }
    Scene.model_validate(scene)
    return scene


def series(closed):
    return build(
        [],
        ((0, 0), (1, 0)),
        lamps=[((1, 0), (1, 1)), ((0, 1), (0, 0))],
        switches=[(((1, 1), (0, 1)), closed)],
    )


def parallel(closed):
    return build(
        [((0, 0), (1, 0)), ((0, 1), (1, 1))],
        ((0, 0), (0, 1)),
        lamps=[((1, 0), (1, 1)), ((1, 0), (2, 0)), ((2, 0), (2, 1))],
        switches=[(((2, 1), (1, 1)), closed)],
    )


def bypass(closed):
    return build(
        [((0, 1), (1, 1)), ((1, 1), (2, 1)), ((2, 1), (2, 0))],
        ((0, 0), (0, 1)),
        lamps=[((0, 0), (1, 0)), ((1, 0), (2, 0))],
        switches=[(((1, 0), (1, 1)), closed)],
    )


def crossed():
    return build(
        [
            ((1, 0), (2, 0)),
            ((2, 1), (2, 2)),
            ((1, 2), (0, 2)),
            ((0, 1), (2, 1)),
            ((1, 0), (1, 2)),
        ],
        ((0, 1), (0, 0)),
        lamps=[((0, 0), (1, 0)), ((2, 0), (2, 1)), ((2, 2), (1, 2)), ((0, 2), (0, 1))],
    )


def test_series_loop_lights_every_lamp_until_a_switch_opens():
    assert answer.lit(series(True)) == ["L1", "L2"]
    assert answer.lit(series(False)) == []


def test_parallel_branch_lights_only_while_its_switch_is_closed():
    assert answer.lit(parallel(True)) == ["L1", "L2", "L3"]
    assert answer.lit(parallel(False)) == ["L1"]


def test_closed_switch_bypassing_a_lamp_leaves_it_dark():
    assert answer.lit(bypass(True)) == ["L1"]
    assert answer.lit(bypass(False)) == ["L1", "L2"]


def shorted(closed):
    return build(
        [((0, 0), (1, 0)), ((1, 1), (0, 1)), ((2, 0), (2, 1)), ((2, 1), (1, 1))],
        ((0, 0), (0, 1)),
        lamps=[((1, 0), (2, 0))],
        switches=[(((1, 0), (1, 1)), closed)],
    )


def test_wire_across_the_battery_lights_nothing():
    assert answer.lit(shorted(True)) == []
    assert answer.lit(shorted(False)) == ["L1"]


def test_crossing_is_not_a_junction():
    scene = crossed()
    assert [point for point, _, _ in crossing.find(scene)] == [(1, 1)]
    assert answer.lit(scene) == ["L1", "L2", "L3", "L4"]
    joined = crossing.as_junctions(scene)
    assert "x0" in joined["nodes"]
    assert answer.lit(joined) == ["L1"]


def test_junction_conducts_where_the_wires_meet_at_a_node():
    scene = crossed()
    scene["nodes"]["n11"] = [1, 1]
    scene["edges"] = [e for e in scene["edges"] if e not in (["n01", "n21"], ["n10", "n12"])]
    scene["edges"] += [["n01", "n11"], ["n11", "n21"], ["n10", "n11"], ["n11", "n12"]]
    assert answer.lit(scene) == ["L1"]


def bridge(extra_lamp):
    nodes = {n: [i, 0] for i, n in enumerate("pnxyz")}
    arm = [["p", "z"], ["z", "x"]] if extra_lamp else [["p", "x"]]
    lamps = [*arm, ["p", "y"], ["x", "n"], ["y", "n"], ["x", "y"]]
    return {
        "nodes": nodes,
        "edges": [["n", "p"], *lamps],
        "battery": ["n", "p"],
        "fixtures": {f"L{i + 1}": edge for i, edge in enumerate(lamps)},
        "valves": [],
    }


def test_balanced_bridge_is_topologically_lit_but_carries_no_current():
    scene = bridge(extra_lamp=False)
    assert answer.lit(scene) == ["L1", "L2", "L3", "L4", "L5"]
    assert answer.balanced(scene) == ["L5"]


def test_unbalanced_bridge_carries_current():
    scene = bridge(extra_lamp=True)
    assert answer.lit(scene) == ["L1", "L2", "L3", "L4", "L5", "L6"]
    assert answer.balanced(scene) == []


@pytest.mark.parametrize("make", [series, parallel, bypass, shorted])
@pytest.mark.parametrize("closed", [True, False])
def test_lit_matches_nonzero_current(make, closed):
    scene = make(closed)
    drawn = answer.currents(scene)
    assert answer.lit(scene) == sorted(label for label, amps in drawn.items() if amps > 1e-9)


def test_trivial_answers_are_rejected():
    assert guard.check(series(True), LONG, *REACH)[0] == "trivial_answer"
    assert guard.check(series(False), LONG, *REACH)[0] == "trivial_answer"


def test_switch_that_never_matters_is_rejected():
    scene = build(
        [((0, 1), (0, 0))],
        ((0, 0), (1, 0)),
        lamps=[((1, 0), (1, 1)), ((1, 1), (0, 1)), ((0, 2), (1, 2))],
        switches=[(((0, 1), (0, 2)), True)],
    )
    assert answer.lit(scene) == ["L1", "L2"]
    assert guard.check(scene, LONG, *REACH)[0] == "switch_independent"


def test_parser_reads_lamp_labels():
    assert parse("ANSWER: L5, l2") == ["L2", "L5"]
    assert parse("ANSWER: NONE") == []
    assert score(["L1"], ["L1", "L2"]) == (False, 0.5)
