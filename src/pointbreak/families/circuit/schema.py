import re

from pydantic import BaseModel, model_validator

from ..pipenet.schema import Style, Valve

LAMP_LABEL = re.compile(r"L\d+")
SWITCH_LABEL = re.compile(r"S\d+")


class Scene(BaseModel):
    grid: tuple[int, int]
    nodes: dict[str, tuple[int, int]]
    edges: list[tuple[str, str]]
    battery: tuple[str, str]
    fixtures: dict[str, tuple[str, str]]
    valves: list[Valve]
    style: Style = Style()

    @model_validator(mode="after")
    def consistent(self):
        cols, rows = self.grid
        for name, (x, y) in self.nodes.items():
            if not (0 <= x < cols and 0 <= y < rows):
                raise ValueError(f"node {name} lies outside the grid")
        if len(set(self.nodes.values())) != len(self.nodes):
            raise ValueError("two nodes share a position")
        keys = [frozenset(edge) for edge in self.edges]
        if len(set(keys)) != len(keys):
            raise ValueError("duplicate edge")
        for a, b in self.edges:
            self._check_edge(a, b)

        parts = {frozenset(self.battery): "battery"}
        lamps = {frozenset(edge): label for label, edge in self.fixtures.items()}
        switches = {frozenset(valve.edge): valve.label for valve in self.valves}
        placed = [*parts, *lamps, *switches]
        if len(set(placed)) != len(placed):
            raise ValueError("two components share an edge")
        for key in placed:
            if key not in keys:
                raise ValueError(f"component edge {sorted(key)} is not a wire")
            a, b = sorted(key)
            (x1, y1), (x2, y2) = self.nodes[a], self.nodes[b]
            if abs(x1 - x2) + abs(y1 - y2) != 1:
                raise ValueError("components sit on edges of length one")
        if len(lamps) != len(self.fixtures) or len(switches) != len(self.valves):
            raise ValueError("duplicate component label")
        if not all(LAMP_LABEL.fullmatch(label) for label in self.fixtures):
            raise ValueError("lamp labels look like L1")
        if not all(SWITCH_LABEL.fullmatch(valve.label) for valve in self.valves):
            raise ValueError("switch labels look like S1")
        return self

    def _check_edge(self, a: str, b: str) -> None:
        if a not in self.nodes or b not in self.nodes:
            raise ValueError(f"edge {a}-{b} uses an unknown node")
        (x1, y1), (x2, y2) = self.nodes[a], self.nodes[b]
        if (x1 == x2) == (y1 == y2):
            raise ValueError(f"edge {a}-{b} is not a straight axis-aligned run")
        for name, (x, y) in self.nodes.items():
            inside_x = min(x1, x2) < x < max(x1, x2) if y1 == y2 else x == x1
            inside_y = min(y1, y2) < y < max(y1, y2) if x1 == x2 else y == y1
            if name not in (a, b) and inside_x and inside_y:
                raise ValueError(f"node {name} lies on the wire {a}-{b}")
