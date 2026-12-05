import os
import tempfile

import networkx as nx
import numpy as np

from .answer import graph_from_scene
from .prompt import ANSWER_FORMAT_LINE

QUESTION = "Which fixture has the lowest pressure? " + ANSWER_FORMAT_LINE
RESERVOIR_HEAD = 50.0
LENGTH = 10.0
DIAMETER = 0.05
ROUGHNESS = 100
DEMAND = 0.0002
TIE = 0.01


def make_question(scene: dict, rng: np.random.Generator) -> str:
    return QUESTION


def _pressures(scene: dict, wntr) -> dict[str, float]:
    graph = graph_from_scene(scene)
    graph.remove_edges_from(tuple(v["edge"]) for v in scene["valves"] if v["closed"])
    side = nx.node_connected_component(graph, scene["source"])
    pressures = {label: 0.0 for label in scene["fixtures"]}
    fixtures = {label: node for label, node in scene["fixtures"].items() if node in side}
    if not fixtures:
        return pressures

    demand = {node: DEMAND for node in fixtures.values()}
    wn = wntr.network.WaterNetworkModel()
    wn.add_reservoir(scene["source"], base_head=RESERVOIR_HEAD)
    for node in sorted(side - {scene["source"]}):
        wn.add_junction(node, base_demand=demand.get(node, 0.0))

    closed = {frozenset(v["edge"]) for v in scene["valves"] if v["closed"]}
    pipes = [*scene["edges"], *([o["from"], o["to"]] for o in scene.get("overpasses", []))]
    for i, (a, b) in enumerate(p for p in pipes if p[0] in side and p[1] in side):
        pipe = wn.add_pipe(f"p{i}", a, b, length=LENGTH, diameter=DIAMETER, roughness=ROUGHNESS)
        if frozenset((a, b)) in closed:
            pipe.initial_status = wntr.network.LinkStatus.Closed

    wn.options.time.duration = 0
    with tempfile.TemporaryDirectory() as work:
        results = wntr.sim.EpanetSimulator(wn).run_sim(file_prefix=os.path.join(work, "temp"))
    node_pressure = results.node["pressure"].loc[0]
    for label, node in fixtures.items():
        pressures[label] = float(node_pressure.loc[node])
    return pressures


def answer(scene: dict, question: str) -> list[str]:
    import wntr

    pressures = _pressures(scene, wntr)
    if not pressures:
        return []
    low = min(pressures.values())
    return sorted(label for label, p in pressures.items() if p <= low + TIE)
