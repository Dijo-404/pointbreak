import copy
import json

import pytest

from pointbreak.attribution.classify import CLASSES, alternatives, classify, consistent_with
from pointbreak.families.pipenet.answer import reachable


def hand_scene(nodes, edges, fixtures, valves, overpasses=()):
    return {
        "grid": [4, 4],
        "nodes": nodes,
        "edges": edges,
        "overpasses": list(overpasses),
        "source": "n0",
        "fixtures": fixtures,
        "valves": [
            {"label": f"V{i + 1}", "edge": edge, "closed": closed}
            for i, (edge, closed) in enumerate(valves)
        ],
    }


@pytest.fixture
def crossing():
    # n0-n1 is fed. The overpass n2-n3 is dry and crosses the fed pipe n0-n1.
    return hand_scene(
        {"n0": [0, 1], "n1": [2, 1], "n2": [1, 0], "n3": [1, 2], "n4": [3, 1], "n5": [3, 2]},
        [["n0", "n1"], ["n1", "n4"], ["n4", "n5"]],
        {"F1": "n2", "F2": "n3", "F3": "n5"},
        [(["n4", "n5"], False)],
        [{"from": "n2", "to": "n3", "crosses": [["n0", "n1"]]}],
    )


@pytest.fixture
def branches():
    # Three branches off the source. V1 and V3 are closed; two branches feed two fixtures each.
    return hand_scene(
        {"n0": [0, 0], "n1": [1, 0], "n2": [0, 1], "n3": [1, 1], "n4": [2, 0], "n5": [0, 2]},
        [["n0", "n1"], ["n0", "n2"], ["n0", "n3"], ["n1", "n4"], ["n2", "n5"]],
        {"F1": "n1", "F2": "n2", "F3": "n3", "F4": "n4", "F5": "n5"},
        [(["n0", "n1"], True), (["n0", "n2"], False), (["n0", "n3"], True)],
    )


def test_alternatives_keys_sizes_and_order(load_scene):
    scene = load_scene("scene_overpass")
    result = alternatives(scene)
    assert list(result) == CLASSES[:-1]
    assert len(result["crossing_as_joint"]) == len(result["valve_ignored"]) == 1
    assert len(result["valve_misread"]) == len(scene["valves"])
    assert len(result["label_error"]) == len(scene["fixtures"])
    assert all(a == sorted(a) for alts in result.values() for a in alts)


def test_input_scene_is_never_changed(load_scene, crossing):
    for scene in (load_scene("scene_overpass"), crossing):
        before = json.dumps(scene, sort_keys=True)
        alternatives(scene)
        classify(scene, ["F1"])
        assert json.dumps(scene, sort_keys=True) == before


def test_crossing_read_as_a_joint(crossing):
    assert reachable(crossing) == ["F3"]
    assert classify(crossing, ["F1", "F2", "F3"]) == "crossing_as_joint"


def test_all_valves_ignored(branches):
    assert reachable(branches) == ["F2", "F5"]
    assert classify(branches, ["F1", "F2", "F3", "F4", "F5"]) == "valve_ignored"


def test_one_valve_misread(branches):
    assert classify(branches, ["F1", "F2", "F4", "F5"]) == "valve_misread"


def test_one_toggled_label_and_one_valve_flip_are_ambiguous(branches):
    assert classify(branches, ["F2", "F3", "F5"]) == "other"


def test_label_error_and_unsorted_input(crossing):
    crossing["fixtures"] = {"F1": "n2", "F2": "n3", "F3": "n5", "F4": "n4", "F5": "n1"}
    assert reachable(crossing) == ["F3", "F4", "F5"]
    assert classify(crossing, ["F5", "F3"]) == "label_error"


def test_several_matching_classes_is_other(load_scene):
    assert classify(load_scene("scene_overpass"), ["F1", "F2", "F3"]) == "other"


def test_no_matching_class_is_other(branches):
    assert classify(branches, ["F9"]) == "other"


def test_two_matches_inside_one_class_count_once(branches):
    branches["valves"].append(copy.deepcopy(branches["valves"][1]))
    assert alternatives(branches)["valve_misread"].count([]) == 2
    assert classify(branches, []) == "valve_misread"


def test_consistent_with_lists_every_matching_class_in_order(load_scene):
    scene = load_scene("scene_overpass")
    assert consistent_with(scene, ["F3", "F1", "F2"]) == CLASSES[:-1]
    assert classify(scene, ["F3", "F1", "F2"]) == "other"


def test_two_classes_are_consistent_but_the_exclusive_class_is_other(branches):
    assert consistent_with(branches, ["F5", "F3", "F2"]) == ["valve_misread", "label_error"]
    assert classify(branches, ["F5", "F3", "F2"]) == "other"


def test_consistent_with_agrees_with_classify_on_a_single_match(crossing):
    assert consistent_with(crossing, ["F1", "F2", "F3"]) == ["crossing_as_joint"]
    assert classify(crossing, ["F1", "F2", "F3"]) == "crossing_as_joint"


def test_consistent_with_nothing_is_empty(branches):
    assert consistent_with(branches, ["F9"]) == []
