import math

import networkx as nx
import numpy as np

from pointbreak.families.pipenet import render
from pointbreak.families.pipenet.answer import reachable
from pointbreak.families.pipenet.overpass import add_overpasses
from pointbreak.families.pipenet.schema import Scene
from pointbreak.rejections import log_rejection

MAX_ATTEMPTS = 200


def sample_scene(params: dict, rng: np.random.Generator) -> dict:
    n_pipes = params["n_pipes"]
    crossing_rate = params["crossing_rate"]
    for attempt in range(1, MAX_ATTEMPTS + 1):
        scene = _sample_once(n_pipes, crossing_rate, rng)
        if scene is None:
            continue
        share = len(reachable(scene)) / len(scene["fixtures"])
        if 0.2 <= share <= 0.8:
            Scene.model_validate(scene)
            try:
                render.label_boxes(scene)
            except ValueError as err:
                log_rejection("render_clash", None, f"attempt={attempt} {err}")
                continue
            return scene
        log_rejection(
            "trivial_answer",
            None,
            f"n_pipes={n_pipes} crossing_rate={crossing_rate} attempt={attempt} share={share:.2f}",
        )
    raise RuntimeError(f"no non-trivial scene after {MAX_ATTEMPTS} attempts")


def _sample_once(n_pipes: int, crossing_rate: float, rng: np.random.Generator) -> dict | None:
    total = n_pipes + 2
    cols = math.ceil(math.sqrt(total))
    rows = math.ceil(total / cols)
    tree = _spanning_tree(cols, rows, rng)

    border_leaves = sorted(
        cell for cell in tree.nodes if tree.degree[cell] == 1 and _on_border(cell, cols, rows)
    )
    if not border_leaves:
        return None
    source = border_leaves[int(rng.integers(len(border_leaves)))]

    while tree.number_of_edges() > n_pipes:
        leaves = sorted(cell for cell in tree.nodes if tree.degree[cell] == 1 and cell != source)
        tree.remove_node(leaves[int(rng.integers(len(leaves)))])

    order = sorted(tree.nodes, key=lambda cell: (cell[1], cell[0]))
    ids = {cell: f"n{i}" for i, cell in enumerate(order)}
    nodes = {ids[cell]: list(cell) for cell in order}
    edges = sorted(tuple(sorted((ids[a], ids[b]))) for a, b in tree.edges)

    leaves = [cell for cell in order if tree.degree[cell] == 1 and cell != source]
    assert leaves, "a scene needs at least one fixture"
    fixtures = {f"F{i + 1}": ids[leaves[j]] for i, j in enumerate(rng.permutation(len(leaves)))}

    m = max(1, round(0.25 * n_pipes))
    valve_edges = [edges[j] for j in rng.choice(len(edges), size=m, replace=False)]
    closed_share = float(rng.uniform(0.2, 0.4))
    closed = set(rng.choice(m, size=round(closed_share * m), replace=False).tolist())
    valves = [
        {"label": f"V{i + 1}", "edge": list(edge), "closed": i in closed}
        for i, edge in enumerate(valve_edges)
    ]

    style = {
        "font": int(rng.integers(3)),
        "line_width": int(rng.integers(2, 5)),
        "tint": [int(v) for v in rng.integers(230, 253, size=3)],
        "closed_share": closed_share,
    }

    scene = {
        "grid": [cols, rows],
        "nodes": nodes,
        "edges": [list(edge) for edge in edges],
        "overpasses": [],
        "source": ids[source],
        "fixtures": fixtures,
        "valves": valves,
        "style": style,
        "names": {},
    }
    count = round(crossing_rate * n_pipes)
    if count > 0:
        scene = add_overpasses(scene, count, rng)
    return scene


def _spanning_tree(cols: int, rows: int, rng: np.random.Generator) -> nx.Graph:
    cells = [(c, r) for r in range(rows) for c in range(cols)]
    pairs = []
    for c, r in cells:
        if c + 1 < cols:
            pairs.append(((c, r), (c + 1, r)))
        if r + 1 < rows:
            pairs.append(((c, r), (c, r + 1)))
    pairs.sort()
    weights = rng.random(len(pairs))
    graph = nx.Graph()
    graph.add_weighted_edges_from((a, b, w) for (a, b), w in zip(pairs, weights))
    return nx.minimum_spanning_tree(graph, weight="weight")


def _on_border(cell: tuple[int, int], cols: int, rows: int) -> bool:
    c, r = cell
    return c in (0, cols - 1) or r in (0, rows - 1)
