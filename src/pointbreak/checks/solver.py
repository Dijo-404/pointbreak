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
