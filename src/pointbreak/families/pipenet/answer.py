import networkx as nx


def graph_from_scene(scene: dict) -> nx.Graph:
    graph = nx.Graph()
    graph.add_nodes_from(scene["nodes"])
    graph.add_edges_from(tuple(edge) for edge in scene["edges"])
    graph.add_edges_from((o["from"], o["to"]) for o in scene.get("overpasses", []))
    return graph


def reachable(scene: dict) -> list[str]:
    graph = graph_from_scene(scene)
    graph.remove_edges_from(tuple(v["edge"]) for v in scene["valves"] if v["closed"])
    reach = nx.node_connected_component(graph, scene["source"])
    return sorted(label for label, node in scene["fixtures"].items() if node in reach)


def answer(scene: dict, question: str) -> list[str]:
    return reachable(scene)
