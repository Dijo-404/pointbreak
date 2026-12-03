import copy
import itertools

import numpy as np

from pointbreak.families.pipenet.answer import graph_from_scene
from pointbreak.families.pipenet.schema import Scene
from pointbreak.rejections import log_rejection

Point = tuple[int, int]


def _orient(a: Point, b: Point, c: Point) -> int:
    cross = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    return (cross > 0) - (cross < 0)


def _on_closed_segment(a: Point, b: Point, p: Point) -> bool:
    return (
        _orient(a, b, p) == 0
        and min(a[0], b[0]) <= p[0] <= max(a[0], b[0])
        and min(a[1], b[1]) <= p[1] <= max(a[1], b[1])
    )


def _properly_crosses(a: Point, b: Point, c: Point, d: Point) -> bool:
    return _orient(a, b, c) * _orient(a, b, d) < 0 and _orient(c, d, a) * _orient(c, d, b) < 0


def _static_crossings(
    u: str, v: str, ids: list[str], points: dict[str, Point], pipes: list[list[str]]
) -> list[list[str]] | None:
    a, b = points[u], points[v]
    if any(n not in (u, v) and _on_closed_segment(a, b, points[n]) for n in ids):
        return None
    crossed = []
    for p, q in pipes:
        pa, pb = points[p], points[q]
        if _orient(a, b, pa) == 0 and _orient(a, b, pb) == 0:
            return None
        if _properly_crosses(a, b, pa, pb):
            crossed.append([p, q])
    return crossed or None


def _blocks_valve(
    u: str, v: str, crossed: list[list[str]], valve_edges: list[list[str]], points: dict[str, Point]
) -> bool:
    for edge in valve_edges:
        if edge in crossed:
            return True
        for end, far in ((u, v), (v, u)):
            if end not in edge:
                continue
            other = edge[0] if edge[1] == end else edge[1]
            ex, ey = points[other][0] - points[end][0], points[other][1] - points[end][1]
            ox, oy = points[far][0] - points[end][0], points[far][1] - points[end][1]
            if abs(ex * oy - ey * ox) < ex * ox + ey * oy:
                return True
    return False


def add_overpasses(scene: dict, count: int, rng: np.random.Generator) -> dict:
    out = copy.deepcopy(scene)
    overpasses = out.setdefault("overpasses", [])
    graph = graph_from_scene(out)
    coords = out["nodes"]
    ids = sorted(coords)
    points = {n: (int(x), int(y)) for n, (x, y) in coords.items()}
    pipes = sorted(sorted(edge) for edge in out["edges"])

    candidates = []
    for u, v in itertools.combinations(ids, 2):
        if graph.has_edge(u, v):
            continue
        if abs(coords[u][0] - coords[v][0]) + abs(coords[u][1] - coords[v][1]) == 1:
            continue
        crossed = _static_crossings(u, v, ids, points, pipes)
        if crossed is not None:
            candidates.append((u, v, crossed))

    valve_edges = [sorted(v["edge"]) for v in out.get("valves", [])]
    segments = [(points[o["from"]], points[o["to"]]) for o in overpasses]
    placed = 0
    for index in rng.permutation(len(candidates)):
        if placed == count:
            break
        u, v, crossed = candidates[index]
        if graph.has_edge(u, v) or _blocks_valve(u, v, crossed, valve_edges, points):
            continue
        a, b = points[u], points[v]
        if any(_properly_crosses(a, b, c, d) for c, d in segments):
            continue
        overpasses.append({"from": u, "to": v, "crosses": crossed})
        graph.add_edge(u, v)
        segments.append((a, b))
        placed += 1

    if placed < count:
        log_rejection("overpass_short", None, f"requested {count}, placed {placed}")
    Scene.model_validate(out)
    return out
