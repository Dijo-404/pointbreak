import math

import networkx as nx
import numpy as np

from pointbreak.families.pipenet import render
from pointbreak.families.pipenet.answer import graph_from_scene, reachable
from pointbreak.families.pipenet.overpass import _blocks_valve, add_overpasses
from pointbreak.families.pipenet.schema import Scene
from pointbreak.rejections import log_rejection

MAX_ATTEMPTS = 200
# scenes up to the original 48-pipe range stay byte-identical to the plain sampler
PLAIN_PIPES = 48


def sample_scene(params: dict, rng: np.random.Generator) -> dict:
    n_pipes = params["n_pipes"]
    crossing_rate = params["crossing_rate"]
    for attempt in range(1, MAX_ATTEMPTS + 1):
        scene = _sample_once(n_pipes, crossing_rate, rng)
        if scene is None:
            continue
        where = f"n_pipes={n_pipes} crossing_rate={crossing_rate} attempt={attempt}"
        share = len(reachable(scene)) / len(scene["fixtures"])
        if n_pipes > PLAIN_PIPES and not (0.2 <= share <= 0.8 and _depends(scene)):
            if not _fits({**scene, "valves": []}):
                log_rejection("render_clash", None, f"{where} no room for labels")
                continue
            scene = next(filter(None, (_close_valves(scene, rng) for _ in range(3))), None)
            if scene is None:
                log_rejection("trivial_answer", None, f"{where} share={share:.2f} no repair")
                continue
            share = len(reachable(scene)) / len(scene["fixtures"])
        if 0.2 <= share <= 0.8:
            Scene.model_validate(scene)
            try:
                render.label_boxes(scene)
            except ValueError as err:
                log_rejection("render_clash", None, f"{where} {err}")
                continue
            return scene
        log_rejection("trivial_answer", None, f"{where} share={share:.2f}")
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


def _close_valves(scene: dict, rng: np.random.Generator) -> dict | None:
    points = scene["nodes"]
    order = [
        edge
        for edge in (scene["edges"][i] for i in rng.permutation(len(scene["edges"])))
        if not any(
            _blocks_valve(o["from"], o["to"], o["crosses"], [edge], points)
            for o in scene["overpasses"]
        )
    ]
    fixtures = scene["fixtures"].values()
    order.sort(key=lambda edge: edge[0] in fixtures or edge[1] in fixtures)
    out = {**scene, "valves": []}
    valves = out["valves"]
    graph = graph_from_scene(scene)
    if scene["overpasses"]:
        bridges = {tuple(sorted(edge)) for edge in nx.bridges(graph)}
        bypassed = [edge for edge in order if tuple(edge) not in bridges]
        if not bypassed:
            return None
        # an overpass bypasses this closed valve, so the answer depends on the overpass
        valves.append({"label": "V1", "edge": list(bypassed[0]), "closed": True})
        graph.remove_edge(*bypassed[0])
    every = {tuple(edge): 1 for edge in order}
    inner = {edge: 1 for edge in every if edge[0] not in fixtures and edge[1] not in fixtures}
    labels = sorted(scene["fixtures"])
    target = rng.uniform(0.3, 0.7)
    count = len(reachable(out))
    # a closed fixture pipe gives the answer away locally, so internal cuts hiding two or more
    # fixtures come first and fixture pipes are cut only to bring the share down to 0.8;
    # a rejected cut loses its capacity, so the next cut for that fixture moves toward the source
    for hide, capacity, stop in ((2, inner, target), (1, inner, target), (1, every, 0.8)):
        nx.set_edge_attributes(graph, capacity, "capacity")
        for j in rng.permutation(len(labels)):
            if count / len(labels) <= stop:
                break
            sink = scene["fixtures"][labels[j]]
            while nx.has_path(graph, scene["source"], sink):
                try:
                    _, (near, _) = nx.minimum_cut(graph, scene["source"], sink)
                except nx.NetworkXUnbounded:
                    break
                cut = sorted(sorted((a, b)) for a in near for b in graph[a] if b not in near)
                valves += [
                    {"label": f"V{len(valves) + i + 1}", "edge": edge, "closed": True}
                    for i, edge in enumerate(cut)
                ]
                now = len(reachable(out))
                if (
                    now / len(labels) >= 0.2
                    and now <= count - hide
                    and _depends(out)
                    and _fits(out)
                ):
                    count = now
                    graph.remove_edges_from(cut)
                else:
                    del valves[len(valves) - len(cut) :]
                    for a, b in cut:
                        del graph[a][b]["capacity"]
    if count / len(labels) > 0.8:
        return None
    base = reachable(out)
    for valve in valves:
        valve["closed"] = False
        valve["closed"] = reachable(out) != base or not _depends(out)
    closed = [v["edge"] for v in valves if v["closed"]]
    valves.clear()
    if not all(_add(out, edge, True, rng) for edge in closed):
        return None
    want = min(max(len(scene["valves"]), (5 * len(closed) + 1) // 2), 5 * len(closed))
    for edge in order:
        if len(valves) == want:
            break
        if edge not in closed:
            _add(out, edge, False, rng)
    if 5 * len(closed) > 2 * len(valves):
        return None
    out["valves"] = [{**valve, "label": f"V{i + 1}"} for i, valve in enumerate(valves)]
    out["style"] = {**scene["style"], "closed_share": len(closed) / len(valves)}
    return out if _depends(out) else None


def _depends(scene: dict) -> bool:
    return not scene["overpasses"] or reachable(scene) != reachable({**scene, "overpasses": []})


def _add(scene: dict, edge: list[str], closed: bool, rng: np.random.Generator) -> bool:
    # a random slot keeps label numbers from telling closed valves apart
    valves = scene["valves"]
    index = int(rng.integers(len(valves) + 1))
    valves.insert(index, {"label": "", "edge": list(edge), "closed": closed})
    for i, valve in enumerate(valves):
        valve["label"] = f"V{i + 1}"
    if _fits(scene):
        return True
    del valves[index]
    return False


def _fits(scene: dict) -> bool:
    try:
        render.label_boxes(scene)
    except ValueError:
        return False
    return True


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
