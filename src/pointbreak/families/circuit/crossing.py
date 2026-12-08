import copy

Point = tuple[int, int]


def find(scene: dict) -> list[tuple[Point, list[str], list[str]]]:
    nodes = scene["nodes"]
    horizontal, vertical = [], []
    for a, b in scene["edges"]:
        (x1, y1), (x2, y2) = nodes[a], nodes[b]
        (horizontal if y1 == y2 else vertical).append((a, b))
    found = []
    for h in horizontal:
        (x1, y), (x2, _) = nodes[h[0]], nodes[h[1]]
        for v in vertical:
            (x, y1), (_, y2) = nodes[v[0]], nodes[v[1]]
            if min(x1, x2) < x < max(x1, x2) and min(y1, y2) < y < max(y1, y2):
                found.append(((x, y), list(h), list(v)))
    return found


def as_junctions(scene: dict) -> dict:
    out = copy.deepcopy(scene)
    nodes = out["nodes"]
    cuts: dict[tuple[str, str], list[tuple[Point, str]]] = {}
    for i, (point, h, v) in enumerate(find(scene)):
        name = f"x{i}"
        nodes[name] = list(point)
        for edge in (h, v):
            cuts.setdefault(tuple(edge), []).append((point, name))
    edges = []
    for a, b in out["edges"]:
        stops = cuts.get((a, b))
        if not stops:
            edges.append([a, b])
            continue
        (x1, y1), (x2, y2) = nodes[a], nodes[b]
        horizontal = y1 == y2
        stops.sort(key=lambda s: s[0][0] if horizontal else s[0][1], reverse=(x1 > x2 or y1 > y2))
        chain = [a, *(name for _, name in stops), b]
        edges += [[p, q] for p, q in zip(chain, chain[1:], strict=False)]
    out["edges"] = edges
    return out
