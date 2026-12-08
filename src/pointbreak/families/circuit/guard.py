import copy

from . import answer, crossing, render

SHARE_LOW = 0.2
SHARE_HIGH = 0.8


def check(scene: dict, low: float = SHARE_LOW, high: float = SHARE_HIGH) -> tuple[str, str] | None:
    lit = answer.lit(scene)
    share = len(lit) / len(scene["fixtures"])
    if not low <= share <= high:
        return "trivial_answer", f"{len(lit)} of {len(scene['fixtures'])} lamps light"
    if not depends_on_switches(scene, lit):
        return "switch_independent", "no switch changes the answer"
    if crossing.find(scene) and answer.lit(crossing.as_junctions(scene)) == lit:
        return "crossing_independent", "joining the crossings leaves the answer unchanged"
    if dark := answer.balanced(scene):
        return "ambiguous", f"balanced bridge leaves {dark} without current"
    if problems := render.label_problems(scene):
        return "illegible", problems[0]
    return None


def depends_on_switches(scene: dict, lit: list[str]) -> bool:
    closed = copy.deepcopy(scene)
    for valve in closed["valves"]:
        valve["closed"] = True
    if answer.lit(closed) == lit:
        return False
    return any(flipped(scene, i) != lit for i in range(len(scene["valves"])))


def flipped(scene: dict, index: int) -> list[str]:
    twin = copy.deepcopy(scene)
    twin["valves"][index]["closed"] = not twin["valves"][index]["closed"]
    return answer.lit(twin)
