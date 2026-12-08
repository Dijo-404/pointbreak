import networkx as nx
import numpy as np

EPS = 1e-9


def _nets(scene: dict) -> dict[str, int]:
    blocked = {frozenset(scene["battery"])}
    blocked |= {frozenset(edge) for edge in scene["fixtures"].values()}
    blocked |= {frozenset(v["edge"]) for v in scene["valves"] if not v["closed"]}
    wires = nx.Graph()
    wires.add_nodes_from(scene["nodes"])
    wires.add_edges_from(edge for edge in scene["edges"] if frozenset(edge) not in blocked)
    return {n: i for i, comp in enumerate(nx.connected_components(wires)) for n in comp}


def lit(scene: dict) -> list[str]:
    net = _nets(scene)
    p, q = (net[n] for n in scene["battery"])
    if p == q:
        return []
    loop = nx.Graph([(p, q)])
    for label, (a, b) in scene["fixtures"].items():
        if net[a] != net[b]:
            loop.add_edges_from([(net[a], label), (label, net[b])])
    block = next(b for b in nx.biconnected_components(loop) if p in b and q in b)
    return sorted(label for label in scene["fixtures"] if label in block)


def currents(scene: dict) -> dict[str, float]:
    net = _nets(scene)
    p, q = (net[n] for n in scene["battery"])
    out = {label: 0.0 for label in scene["fixtures"]}
    graph = nx.Graph()
    graph.add_nodes_from(set(net.values()))
    lamps = [(label, net[a], net[b]) for label, (a, b) in scene["fixtures"].items()]
    graph.add_edges_from((u, v) for _, u, v in lamps if u != v)
    if p == q or not nx.has_path(graph, p, q):
        return out
    reach = sorted(nx.node_connected_component(graph, p))
    index = {n: i for i, n in enumerate(reach)}
    laplacian = np.zeros((len(reach), len(reach)))
    for _, u, v in lamps:
        if u != v and u in index:
            i, j = index[u], index[v]
            laplacian[i, i] += 1
            laplacian[j, j] += 1
            laplacian[i, j] -= 1
            laplacian[j, i] -= 1
    volts = np.zeros(len(reach))
    volts[index[p]] = 1.0
    free = [i for n, i in index.items() if n not in (p, q)]
    if free:
        rhs = -laplacian[np.ix_(free, [index[p]])][:, 0]
        volts[free] = np.linalg.solve(laplacian[np.ix_(free, free)], rhs)
    for label, u, v in lamps:
        if u in index and v in index:
            out[label] = abs(float(volts[index[u]] - volts[index[v]]))
    return out


def balanced(scene: dict) -> list[str]:
    drawn = currents(scene)
    return [label for label in lit(scene) if drawn[label] < EPS]


def answer(scene: dict, question: str) -> list[str]:
    return lit(scene)
