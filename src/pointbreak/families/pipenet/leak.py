import itertools
import re

import networkx as nx
import numpy as np

from .answer import graph_from_scene
from .prompt import ANSWER_FORMAT_LINE

QUESTION = (
    "Which smallest set of valves isolates a leak on pipe P ({u} to {v})? " + ANSWER_FORMAT_LINE
)
MAX_VALVES = 16
_PIPE = re.compile(r"pipe P \((\S+) to (\S+)\)\?")


def _source_side(graph: nx.Graph, source: str) -> set[str]:
    return nx.node_connected_component(graph, source)


def _isolating(scene: dict, u: str, v: str) -> list[tuple[str, ...]]:
    open_valves = sorted((x["label"], tuple(x["edge"])) for x in scene["valves"] if not x["closed"])
    if len(open_valves) > MAX_VALVES:
        raise ValueError(f"{len(open_valves)} open valves exceeds the brute-force cap {MAX_VALVES}")
    base = graph_from_scene(scene)
    base.remove_edges_from(tuple(x["edge"]) for x in scene["valves"] if x["closed"])
    labels = [label for label, _ in open_valves]
    edge_of = dict(open_valves)
    for size in range(len(labels) + 1):
        found = []
        for combo in itertools.combinations(labels, size):
            graph = base.copy()
            graph.remove_edges_from(edge_of[label] for label in combo)
            side = _source_side(graph, scene["source"])
            if u not in side and v not in side:
                found.append(combo)
        if found:
            return found
    return []


def make_question(scene: dict, rng: np.random.Generator) -> str:
    reach = _source_side(graph_from_scene(scene), scene["source"])
    candidates = sorted(tuple(e) for e in scene["edges"] if reach & set(e))
    if not candidates:
        raise ValueError("no pipe is reachable from the source")
    start = int(rng.integers(len(candidates)))
    for offset in range(len(candidates)):
        u, v = candidates[(start + offset) % len(candidates)]
        if len(_isolating(scene, u, v)) == 1:
            return QUESTION.format(u=u, v=v)
    raise ValueError("no pipe has a unique smallest isolating valve set")


def answer(scene: dict, question: str) -> list[str]:
    u, v = _PIPE.search(question).groups()
    found = _isolating(scene, u, v)
    return list(min(found)) if found else []
