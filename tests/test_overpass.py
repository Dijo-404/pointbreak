import copy
import itertools
import json
from fractions import Fraction
from pathlib import Path

import networkx as nx
import numpy as np
import pytest

from pointbreak.families.pipenet.overpass import _blocks_valve, add_overpasses
from pointbreak.families.pipenet.schema import Scene

FIXTURE = Path(__file__).parent / "fixtures" / "scene_overpass.json"

HAND = {
    "grid": [3, 2],
    "nodes": {"n0": [1, 0], "n1": [1, 1], "n2": [0, 0], "n3": [2, 1], "n4": [2, 0]},
    "edges": [["n0", "n1"]],
    "overpasses": [],
    "source": "n0",
    "fixtures": {"F1": "n3"},
    "valves": [],
}


@pytest.fixture(autouse=True)
def _log_in_tmp(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)


def _point(scene, node):
    x, y = scene["nodes"][node]
    return Fraction(x), Fraction(y)


def _orient(a, b, c):
    cross = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    return (cross > 0) - (cross < 0)


def _on_closed_segment(a, b, p):
    return (
        _orient(a, b, p) == 0
        and min(a[0], b[0]) <= p[0] <= max(a[0], b[0])
        and min(a[1], b[1]) <= p[1] <= max(a[1], b[1])
    )


def _proper(a, b, c, d):
    return _orient(a, b, c) * _orient(a, b, d) < 0 and _orient(c, d, a) * _orient(c, d, b) < 0


def _random_tree_scene(rng):
    width, height = 6, 6
    while True:
        size = int(rng.integers(6, 16))
        cells = rng.choice(width * height, size=size, replace=False)
        names = {f"n{i}": [int(c % width), int(c // width)] for i, c in enumerate(cells)}
        graph = nx.Graph()
        graph.add_nodes_from(names)
        for a, b in itertools.combinations(names, 2):
            (xa, ya), (xb, yb) = names[a], names[b]
            if abs(xa - xb) + abs(ya - yb) == 1:
                graph.add_edge(a, b, weight=float(rng.random()))
        if nx.is_connected(graph):
            break
    tree = nx.minimum_spanning_tree(graph, weight="weight")
    return {
        "grid": [width, height],
        "nodes": names,
        "edges": [sorted(e) for e in tree.edges],
        "overpasses": [],
        "source": "n0",
        "fixtures": {},
        "valves": [],
    }


def _check_overpass(scene, overpass, earlier):
    a_name, b_name = overpass["from"], overpass["to"]
    assert a_name < b_name
    a, b = _point(scene, a_name), _point(scene, b_name)
    ax, ay = scene["nodes"][a_name]
    bx, by = scene["nodes"][b_name]
    assert abs(ax - bx) + abs(ay - by) != 1
    for node in scene["nodes"]:
        if node not in (a_name, b_name):
            assert not _on_closed_segment(a, b, _point(scene, node))
    crossed = []
    for u, v in scene["edges"]:
        c, d = _point(scene, u), _point(scene, v)
        assert not (_orient(a, b, c) == 0 and _orient(a, b, d) == 0)
        if _proper(a, b, c, d):
            crossed.append(sorted([u, v]))
    assert crossed
    assert overpass["crosses"] == sorted(crossed)
    for other in earlier:
        c, d = _point(scene, other["from"]), _point(scene, other["to"])
        assert not _proper(a, b, c, d)


def test_hand_built_example_exact_entry():
    out = add_overpasses(HAND, 1, np.random.default_rng(0))
    assert out["overpasses"] == [{"from": "n2", "to": "n3", "crosses": [["n0", "n1"]]}]


def test_overpass_skips_a_valve_pipe():
    scene = copy.deepcopy(HAND)
    scene["valves"] = [{"label": "V1", "edge": ["n1", "n0"], "closed": True}]
    assert add_overpasses(scene, 1, np.random.default_rng(0))["overpasses"] == []


def test_overpass_leaving_a_valve_pipe_end_at_a_shallow_angle_is_blocked():
    points = {"a": (0, 0), "b": (1, 0), "far": (4, 1), "steep": (1, 2), "back": (-3, 1)}
    valves = [["a", "b"]]
    assert _blocks_valve("a", "far", [], valves, points)
    assert _blocks_valve("far", "a", [], valves, points)
    assert not _blocks_valve("a", "steep", [], valves, points)
    assert not _blocks_valve("a", "back", [], valves, points)
    assert not _blocks_valve("b", "far", [], valves, points)


def test_hand_built_rejects_node_on_segment_and_empty_crossing(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    out = add_overpasses(HAND, 2, np.random.default_rng(0))
    assert [(o["from"], o["to"]) for o in out["overpasses"]] == [("n2", "n3")]
    rows = (tmp_path / "reports" / "rejections.jsonl").read_text().splitlines()
    assert json.loads(rows[0])["kind"] == "overpass_short"


def test_property_random_trees_have_exact_crossings():
    rng = np.random.default_rng(12345)
    placed = 0
    for _ in range(200):
        scene = _random_tree_scene(rng)
        out = add_overpasses(scene, 4, rng)
        earlier = []
        for overpass in out["overpasses"]:
            _check_overpass(out, overpass, earlier)
            earlier.append(overpass)
        placed += len(out["overpasses"])
    assert placed > 100


def test_input_not_mutated():
    scene = json.loads(FIXTURE.read_text())
    before = copy.deepcopy(scene)
    add_overpasses(scene, 3, np.random.default_rng(7))
    assert scene == before


def test_same_seed_same_output():
    scene = _random_tree_scene(np.random.default_rng(99))
    first = add_overpasses(scene, 4, np.random.default_rng(5))
    second = add_overpasses(scene, 4, np.random.default_rng(5))
    assert first == second


def test_shortfall_logs_overpass_short(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    scene = {
        "grid": [2, 1],
        "nodes": {"n0": [0, 0], "n1": [1, 0]},
        "edges": [["n0", "n1"]],
        "overpasses": [],
        "source": "n0",
        "fixtures": {},
        "valves": [],
    }
    out = add_overpasses(scene, 1, np.random.default_rng(0))
    assert out["overpasses"] == []
    row = json.loads((tmp_path / "reports" / "rejections.jsonl").read_text())
    assert row == {"detail": "requested 1, placed 0", "kind": "overpass_short", "task_id": None}


def test_output_validates_with_scene_schema():
    for scene in (HAND, json.loads(FIXTURE.read_text())):
        out = add_overpasses(scene, 3, np.random.default_rng(3))
        Scene.model_validate(out)


def test_fixture_scene_is_accepted_and_keeps_existing_overpass():
    scene = json.loads(FIXTURE.read_text())
    out = add_overpasses(scene, 2, np.random.default_rng(11))
    assert out["overpasses"][0] == scene["overpasses"][0]
    earlier = [scene["overpasses"][0]]
    for overpass in out["overpasses"][1:]:
        _check_overpass(out, overpass, earlier)
        earlier.append(overpass)
    assert out["overpasses"] == scene["overpasses"]
    Scene.model_validate(out)


def test_collinear_candidate_is_rejected():
    # n2-n3 lies on the line of the long n0-n1 pipe and is the only candidate crossing n4-n5.
    scene = {
        "grid": [8, 3],
        "nodes": {
            "n0": [0, 1],
            "n1": [4, 1],
            "n2": [5, 1],
            "n3": [7, 1],
            "n4": [6, 0],
            "n5": [6, 2],
        },
        "edges": [["n0", "n1"], ["n4", "n5"]],
        "overpasses": [],
        "source": "n0",
        "fixtures": {},
        "valves": [],
    }
    for seed in range(5):
        out = add_overpasses(scene, 3, np.random.default_rng(seed))
        assert out["overpasses"] == []
