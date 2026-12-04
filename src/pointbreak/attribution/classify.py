import copy

from ..families.pipenet.answer import reachable

CLASSES = ["crossing_as_joint", "valve_ignored", "valve_misread", "label_error", "other"]


def _crossings_as_joints(scene: dict) -> list[str]:
    joined = copy.deepcopy(scene)
    for i, over in enumerate(joined.get("overpasses", [])):
        for a, b in over["crosses"]:
            node = f"x{i}_{a}_{b}"
            joined["nodes"][node] = None
            joined["edges"] += [[node, end] for end in (over["from"], over["to"], a, b)]
    return reachable(joined)


def _flipped(scene: dict, index: int) -> list[str]:
    changed = copy.deepcopy(scene)
    changed["valves"][index]["closed"] = not changed["valves"][index]["closed"]
    return reachable(changed)


def alternatives(scene: dict) -> dict[str, list[list[str]]]:
    all_open = copy.deepcopy(scene)
    for valve in all_open["valves"]:
        valve["closed"] = False
    truth = set(reachable(scene))
    return {
        "crossing_as_joint": [_crossings_as_joints(scene)],
        "valve_ignored": [reachable(all_open)],
        "valve_misread": [_flipped(scene, i) for i in range(len(scene["valves"]))],
        "label_error": [sorted(truth ^ {label}) for label in sorted(scene["fixtures"])],
    }


def classify(scene: dict, predicted: list[str]) -> str:
    matches = consistent_with(scene, predicted)
    return matches[0] if len(matches) == 1 else "other"


def consistent_with(scene: dict, predicted: list[str]) -> list[str]:
    wanted = sorted(predicted)
    return [name for name, answers in alternatives(scene).items() if wanted in answers]
