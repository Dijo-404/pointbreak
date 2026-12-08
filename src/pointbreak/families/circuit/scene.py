import math
from collections import Counter

import networkx as nx
import numpy as np

from pointbreak.rejections import log_rejection

from . import guard
from .schema import Scene

Cell = tuple[int, int]

MAX_ATTEMPTS = 300
PLACEMENTS = 4
STATE_DRAWS = 8
SPARE = 0.3
STALLS = 25


def sample_scene(
    params: dict, rng: np.random.Generator, long_side: int, low: float, high: float
) -> dict:
    n, rate = params["n_pipes"], params["crossing_rate"]
    rejected: Counter = Counter()
    for _ in range(MAX_ATTEMPTS):
        graph = _topology(n, rate, rng)
        if graph is None:
            rejected["no_topology"] += 1
            continue
        for _ in range(PLACEMENTS):
            scene = _place(graph, n, rng)
            for _ in range(STATE_DRAWS):
                _set_states(scene, rng)
                verdict = guard.check(scene, long_side, low, high)
                if verdict is None:
                    Scene.model_validate(scene)
                    _log(rejected, n, rate)
                    return scene
                rejected[verdict[0]] += 1
    _log(rejected, n, rate)
    raise RuntimeError(f"no sound circuit after {MAX_ATTEMPTS} attempts")


def _log(rejected: Counter, n: int, rate: float) -> None:
    for kind, count in sorted(rejected.items()):
        log_rejection(kind, None, f"n_pipes={n} crossing_rate={rate} rejected {count} drafts")


def _grid(parts: int, holes: int) -> tuple[int, int]:
    total = math.ceil(1.1 * parts) + 3 * holes + 4
    cols = math.ceil(math.sqrt(total))
    return cols, math.ceil(total / cols)


def _holes(cols: int, rows: int, count: int, rng: np.random.Generator) -> list[tuple[int, int]]:
    spots = [(c, r) for r in range(1, rows - 1) for c in range(1, cols - 1)]
    chosen: list[tuple[int, int]] = []
    for i in rng.permutation(len(spots)):
        c, r = spots[i]
        if len(chosen) == count:
            break
        if all(abs(c - hc) + abs(r - hr) >= 2 for hc, hr in chosen):
            chosen.append((c, r))
    return sorted(chosen)


def _topology(n: int, rate: float, rng: np.random.Generator) -> nx.Graph | None:
    parts = n + 1
    crossings = round(rate * n)
    cols, rows = _grid(parts, crossings)
    holes = _holes(cols, rows, crossings, rng)
    lattice = nx.grid_2d_graph(cols, rows)
    lattice.remove_nodes_from(holes)
    pairs = sorted(tuple(sorted(edge)) for edge in lattice.edges)
    weights = rng.random(len(pairs))
    weighted = nx.Graph()
    weighted.add_weighted_edges_from((a, b, w) for (a, b), w in zip(pairs, weights, strict=True))
    tree = nx.minimum_spanning_tree(weighted)
    loop_share = rng.uniform(0.25, 0.6)
    graph = nx.Graph(tree.edges)
    for a, b in pairs:
        if not tree.has_edge(a, b) and rng.random() < loop_share:
            graph.add_edge(a, b)
    wires = []
    for c, r in holes:
        wires += [((c - 1, r), (c + 1, r)), ((c, r - 1), (c, r + 1))]
    graph.add_edges_from(wires)
    graph = nx.k_core(graph, 2).copy()
    kept = [wire for wire in wires if graph.has_edge(*wire)]
    want = parts + max(2, round(SPARE * parts))
    stalled = 0
    while len(_short(graph)) > want and stalled < STALLS:
        a, b = _short(graph)[int(rng.integers(len(_short(graph))))]
        trial = graph.copy()
        trial.remove_edge(a, b)
        trial = nx.k_core(trial, 2).copy()
        if (
            all(trial.has_edge(*wire) for wire in kept)
            and len(_short(trial)) >= parts
            and nx.is_connected(trial)
        ):
            graph = trial
            stalled = 0
        else:
            stalled += 1
    return graph if len(_short(graph)) >= parts else None


def _short(graph: nx.Graph) -> list[tuple[Cell, Cell]]:
    return sorted(e for e in map(tuple, map(sorted, graph.edges)) if _unit(e))


def _unit(edge: tuple[Cell, Cell]) -> bool:
    return abs(edge[0][0] - edge[1][0]) + abs(edge[0][1] - edge[1][1]) == 1


def _place(graph: nx.Graph, n: int, rng: np.random.Generator) -> dict:
    cells = sorted(graph.nodes, key=lambda p: (p[1], p[0]))
    rank = {cell: i for i, cell in enumerate(cells)}
    ids = {cell: f"n{i}" for i, cell in enumerate(cells)}
    edges = sorted(tuple(sorted(edge, key=rank.get)) for edge in graph.edges)
    short = [edge for edge in edges if _unit(edge)]
    order = [short[i] for i in rng.permutation(len(short))]
    lamps = int(rng.integers(max(2, round(0.35 * n)), min(n - 1, round(0.65 * n)) + 1))
    battery = order[0] if rng.integers(2) else order[0][::-1]
    cols, rows = max(c for c, _ in cells) + 1, max(r for _, r in cells) + 1
    return {
        "grid": [cols, rows],
        "nodes": {ids[c]: list(c) for c in cells},
        "edges": [[ids[a], ids[b]] for a, b in edges],
        "battery": [ids[p] for p in battery],
        "fixtures": {
            f"L{i + 1}": [ids[p] for p in edge] for i, edge in enumerate(order[1 : 1 + lamps])
        },
        "valves": [
            {"label": f"S{i + 1}", "edge": [ids[p] for p in edge], "closed": True}
            for i, edge in enumerate(order[1 + lamps : 1 + n])
        ],
        "style": {
            "font": int(rng.integers(3)),
            "line_width": int(rng.integers(2, 5)),
            "tint": [int(v) for v in rng.integers(230, 253, size=3)],
            "closed_share": 1.0,
        },
    }


def _set_states(scene: dict, rng: np.random.Generator) -> None:
    valves = scene["valves"]
    closed = round(rng.uniform(0.5, 0.85) * len(valves))
    shut = set(rng.choice(len(valves), size=closed, replace=False).tolist())
    for i, valve in enumerate(valves):
        valve["closed"] = i in shut
    scene["style"]["closed_share"] = closed / len(valves)
