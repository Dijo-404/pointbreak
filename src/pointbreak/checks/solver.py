import itertools
import re

LEAK = "isolates a leak"
PRESSURE = "lowest pressure"
PARTIAL_NOTE = "pressure argmin needs EPANET (wntr); only the reachable-set bound is checked"
_PIPE = re.compile(r"pipe P \((\S+) to (\S+)\)\?")
_FEED = re.compile(r"the pipe that feeds (\S+)\?")


def reference(item: dict) -> list[str]:
    closed = {frozenset(v["edge"]) for v in item["valves"] if v["closed"]}
    pipes = [*item["edges"], *((o["from"], o["to"]) for o in item.get("overpasses", []))]
    neighbours: dict[str, list[str]] = {node: [] for node in item["nodes"]}
    for a, b in pipes:
        if frozenset((a, b)) not in closed:
            neighbours[a].append(b)
            neighbours[b].append(a)
    reached = {item["source"]}
    queue = [item["source"]]
    for node in queue:
        for other in neighbours[node]:
            if other not in reached:
                reached.add(other)
                queue.append(other)
    return sorted(label for label, node in item["fixtures"].items() if node in reached)


def _pipe(ends) -> frozenset:
    a, b = ends
    return frozenset((a, b))


def _pipes(item: dict) -> set[frozenset]:
    return {_pipe(e) for e in item["edges"]} | {
        _pipe((o["from"], o["to"])) for o in item.get("overpasses", [])
    }


def _reached(source: str, pipes: set[frozenset]) -> set[str]:
    seen, stack = {source}, [source]
    while stack:
        node = stack.pop()
        for pipe in pipes:
            if node in pipe:
                (other,) = pipe - {node}
                if other not in seen:
                    seen.add(other)
                    stack.append(other)
    return seen


def _leak_pipe(item: dict, question: str) -> tuple[str, str]:
    fed = _FEED.search(question)
    if fed is None:
        return _PIPE.search(question).groups()
    node = item["fixtures"][fed.group(1)]
    incident = [sorted(p) for p in _pipes(item) if node in p]
    if len(incident) != 1:
        raise ValueError(f"fixture {fed.group(1)} has {len(incident)} pipes")
    return tuple(incident[0])


def leak_valves(item: dict, question: str) -> list[str]:
    u, v = _leak_pipe(item, question)
    closed = {_pipe(x["edge"]) for x in item["valves"] if x["closed"]}
    open_valves = [(x["label"], _pipe(x["edge"])) for x in item["valves"] if not x["closed"]]
    pipes = _pipes(item)
    for size in range(len(open_valves) + 1):
        found = []
        for combo in itertools.combinations(open_valves, size):
            blocked = closed | {edge for _, edge in combo}
            if not {u, v} & _reached(item["source"], pipes - blocked):
                found.append(sorted(label for label, _ in combo))
        if len(found) == 1:
            return found[0]
        if len(found) > 1:
            raise ValueError(f"{len(found)} smallest valve sets, expected one")
    return []


def pressure_bound(item: dict) -> set[str]:
    closed = {_pipe(x["edge"]) for x in item["valves"] if x["closed"]}
    reach = _reached(item["source"], _pipes(item) - closed)
    return {label for label, node in item["fixtures"].items() if node in reach}


def agrees(record: dict) -> tuple[bool, bool]:
    # exact is False for pressure: hydraulics is not reimplemented, only the reachable set.
    scene, question, answer = record["scene"], record["question"], record["answer"]
    if PRESSURE in question:
        reachable = pressure_bound(scene)
        if not reachable:
            return answer == [], False
        return bool(answer) and set(answer) <= reachable, False
    if LEAK in question:
        return leak_valves(scene, question) == answer, True
    return reference(scene) == answer, True
