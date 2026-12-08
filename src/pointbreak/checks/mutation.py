import copy
import json
import math
from collections import Counter
from collections.abc import Callable
from pathlib import Path

import numpy as np

from ..config import Config
from ..families.pipenet import answer, scene
from ..families.pipenet.prompt import FORMAL_QUESTION
from ..families.pipenet.schema import Scene
from .solver import reference

FIXTURES = Path(__file__).resolve().parents[3] / "tests" / "fixtures"
REPORT = Path("reports/mutation.json")
RANDOM_SCENES = 200

Engine = Callable[[dict, str], list[str]]


def _hand_scene(nodes: dict, edges: list, fixtures: dict, closed: list) -> dict:
    return {
        "grid": [3, 3],
        "nodes": nodes,
        "edges": edges,
        "overpasses": [],
        "source": "n0",
        "fixtures": fixtures,
        "valves": [
            {"label": f"V{i + 1}", "edge": edge, "closed": True} for i, edge in enumerate(closed)
        ],
    }


HAND_BUILT = (
    # Both closed valves matter, so honouring only the first one is wrong.
    _hand_scene(
        {"n0": [0, 0], "n1": [1, 0], "n2": [2, 0], "n3": [1, 1]},
        [["n0", "n1"], ["n1", "n2"], ["n1", "n3"]],
        {"F1": "n2", "F2": "n3"},
        [["n1", "n2"], ["n1", "n3"]],
    ),
    # The closed valve separates the source from its first neighbour, n1.
    _hand_scene(
        {"n0": [1, 0], "n1": [0, 0], "n2": [2, 0], "n3": [0, 1], "n4": [2, 1]},
        [["n0", "n1"], ["n0", "n2"], ["n1", "n3"], ["n2", "n4"]],
        {"F1": "n3", "F2": "n4"},
        [["n0", "n1"]],
    ),
)


def _mutant(change: Callable[[dict], None]) -> Engine:
    def engine(item: dict, question: str) -> list[str]:
        broken = copy.deepcopy(item)
        change(broken)
        return answer.answer(broken, question)

    return engine


def _ignore_valves(item: dict) -> None:
    item["valves"] = []


def _first_closed_only(item: dict) -> None:
    item["valves"] = [v for v in item["valves"] if v["closed"]][:1]


def _ignore_overpasses(item: dict) -> None:
    item["overpasses"] = []


def _crossings_as_joints(item: dict) -> None:
    for over in item.get("overpasses", []):
        for crossed in over["crosses"]:
            item["edges"] += [[end, node] for end in (over["from"], over["to"]) for node in crossed]


def _from_neighbour(item: dict) -> None:
    near = sorted(answer.graph_from_scene(item).neighbors(item["source"]))
    if near:
        item["source"] = near[0]


def _t_junction_as_crossing(item: dict) -> None:
    degree = Counter(node for edge in item["edges"] for node in edge)
    joints = sorted(node for node, d in degree.items() if d >= 3)
    if joints:
        branch = [edge for edge in item["edges"] if joints[0] in edge][-1]
        item["edges"].remove(branch)


def _swap_fixtures(item: dict) -> None:
    labels = sorted(item["fixtures"])
    if len(labels) > 1:
        a, b = labels[:2]
        fixtures = item["fixtures"]
        fixtures[a], fixtures[b] = fixtures[b], fixtures[a]


def _near_ends_joined(item: dict) -> None:
    piped = {frozenset(pipe) for pipe in item["edges"]}
    nodes = item["nodes"]
    for a in sorted(nodes):
        for b in sorted(nodes):
            near = abs(nodes[a][0] - nodes[b][0]) + abs(nodes[a][1] - nodes[b][1]) == 1
            if a < b and near and frozenset((a, b)) not in piped:
                item["edges"].append([a, b])


def _first_valve_inverted(item: dict) -> None:
    for valve in item["valves"]:
        if valve["label"] == "V1":
            valve["closed"] = not valve["closed"]


def _label_to_nearest_wrong(item: dict) -> None:
    fixtures, nodes = item["fixtures"], item["nodes"]
    label = min(fixtures, default=None)
    others = {f: n for f, n in fixtures.items() if n != fixtures.get(label)}
    if others:
        x, y = nodes[fixtures[label]]
        near = min(others, key=lambda f: (math.dist((x, y), nodes[others[f]]), f))
        fixtures[label] = others[near]


CATEGORIES = {
    "ignore_closed_valves": "wrong valve state",
    "first_closed_valve_only": "wrong valve state",
    "first_valve_inverted": "wrong valve state",
    "ignore_overpasses": "overpass",
    "crossings_as_joints": "ambiguous junction",
    "t_junction_as_crossing": "ambiguous junction",
    "near_pipe_ends_joined": "ambiguous junction",
    "search_from_neighbour": "source",
    "swap_two_fixtures": "label association",
    "label_to_nearest_wrong_fixture": "label association",
    "always_all_fixtures": "trivial answer",
    "always_none": "trivial answer",
}

MUTANTS: dict[str, Engine] = {
    "ignore_closed_valves": _mutant(_ignore_valves),
    "first_closed_valve_only": _mutant(_first_closed_only),
    "ignore_overpasses": _mutant(_ignore_overpasses),
    "crossings_as_joints": _mutant(_crossings_as_joints),
    "t_junction_as_crossing": _mutant(_t_junction_as_crossing),
    "search_from_neighbour": _mutant(_from_neighbour),
    "swap_two_fixtures": _mutant(_swap_fixtures),
    "near_pipe_ends_joined": _mutant(_near_ends_joined),
    "first_valve_inverted": _mutant(_first_valve_inverted),
    "label_to_nearest_wrong_fixture": _mutant(_label_to_nearest_wrong),
    "always_all_fixtures": lambda item, question: sorted(item["fixtures"]),
    "always_none": lambda item, question: [],
}


def build_corpus(cfg: Config) -> list[dict]:
    corpus = [
        json.loads((FIXTURES / f"{n}.json").read_text()) for n in ("scene_basic", "scene_overpass")
    ]
    for item in corpus:
        Scene.model_validate(item)
    corpus += copy.deepcopy(list(HAND_BUILT))
    params = {
        name: round((s.low + s.high) / 2) if s.kind == "int" else (s.low + s.high) / 2
        for name, s in cfg.params.items()
    }
    try:
        corpus += [
            scene.sample_scene(params, np.random.default_rng(cfg.global_seed + i))
            for i in range(RANDOM_SCENES)
        ]
    except NotImplementedError:
        pass
    return corpus


def _twin(item: dict) -> dict | None:
    base = reference(item)
    for i in range(len(item["valves"])):
        twin = copy.deepcopy(item)
        twin["valves"][i]["closed"] = not twin["valves"][i]["closed"]
        if reference(twin) != base:
            return twin
    return None


def _detector(engine: Engine, cases: list[tuple[dict, list[str], dict | None]]) -> str | None:
    if any(engine(item, FORMAL_QUESTION) != truth for item, truth, _ in cases):
        return "differential"
    if any(
        twin is not None and engine(item, FORMAL_QUESTION) == engine(twin, FORMAL_QUESTION)
        for item, _, twin in cases
    ):
        return "twin"
    return None


def run_mutation(cfg: Config) -> dict:
    cases = [(item, reference(item), _twin(item)) for item in build_corpus(cfg)]
    control = all(answer.answer(item, FORMAL_QUESTION) == truth for item, truth, _ in cases)
    mutants = []
    for name, engine in MUTANTS.items():
        detected = _detector(engine, cases)
        mutants.append(
            {
                "name": name,
                "category": CATEGORIES[name],
                "killed": detected is not None,
                "detected_by": detected,
            }
        )
    killed = sum(m["killed"] for m in mutants)
    result = {
        "ok": control and killed == len(mutants),
        "killed": killed,
        "total": len(mutants),
        "mutants": mutants,
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    return result
