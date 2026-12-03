import copy
import hashlib
import math

import numpy as np
import pytest
from PIL import ImageFont

from pointbreak.families.pipenet import fonts, render

INK = (20, 20, 20)
UNIT = 1024 / 5
TINT = (250, 246, 238)
BASIC_HASH = "bed690cf128543d0ba0f555868f42a01f69a751467441594b144c05a9f1f5b7b"


@pytest.fixture(autouse=True)
def default_font(monkeypatch):
    monkeypatch.setattr(fonts, "load_font", lambda index, size: ImageFont.load_default())


def draw(scene, seed=0):
    return render.draw_clean(scene, np.random.default_rng(seed))


def at(img, point):
    return img.getpixel((round(point[0]), round(point[1])))


def near(node, dx, dy):
    x, y = node
    return (x + dx * UNIT, y + dy * UNIT)


def segment_distance(p, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(p[0] - (ax + t * dx), p[1] - (ay + t * dy))


def test_canvas_is_rgb_with_fixed_long_side(load_scene):
    basic = draw(load_scene("scene_basic"))
    overpass = draw(load_scene("scene_overpass"))
    assert basic.mode == "RGB"
    assert basic.size == overpass.size == (1024, 819)


def test_background_is_tint(load_scene):
    img = draw(load_scene("scene_basic"))
    assert at(img, (5, 5)) == TINT


def test_joint_gets_dot(load_scene):
    scene = load_scene("scene_basic")
    n1 = render.node_pixels(scene)["n1"]
    img = draw(scene)
    assert at(img, near(n1, 0, -0.05)) == INK


def test_bend_gets_no_dot(load_scene):
    scene = load_scene("scene_basic")
    n4 = render.node_pixels(scene)["n4"]
    img = draw(scene)
    assert at(img, near(n4, -0.05, 0.05)) == TINT


def test_overpass_endpoint_gets_dot_at_degree_two(load_scene):
    scene = load_scene("scene_overpass")
    n3 = render.node_pixels(scene)["n3"]
    img = draw(scene)
    assert at(img, near(n3, 0.05, -0.05)) == INK


def test_crossing_has_no_dot_or_fill(load_scene):
    scene = load_scene("scene_overpass")
    nodes = render.node_pixels(scene)
    cross = ((nodes["n2"][0]), (nodes["n2"][1] + nodes["n4"][1]) / 2)
    img = draw(scene)
    assert at(img, cross) == INK
    lines = [(nodes["n2"], nodes["n4"]), (nodes["n3"], nodes["n6"])]
    reach = round(render.DOT_RADIUS * UNIT)
    lw = scene["style"]["line_width"]
    for dx in range(-reach, reach + 1, 2):
        for dy in range(-reach, reach + 1, 2):
            p = (cross[0] + dx, cross[1] + dy)
            if all(segment_distance(p, a, b) > lw for a, b in lines):
                assert at(img, p) == TINT


def test_closed_and_open_bowties_differ(load_scene):
    scene = load_scene("scene_basic")
    nodes = render.node_pixels(scene)
    img = draw(scene)
    closed_mid = ((nodes["n2"][0]), (nodes["n2"][1] + nodes["n4"][1]) / 2)
    open_mid = ((nodes["n1"][0]), (nodes["n1"][1] + nodes["n6"][1]) / 2)
    along = 0.6 * render.BOWTIE_LENGTH * UNIT
    across = 0.3 * render.BOWTIE_HALF * UNIT
    assert at(img, (closed_mid[0] + across, closed_mid[1] + along)) == INK
    assert at(img, (open_mid[0] + across, open_mid[1] + along)) == TINT


def test_render_is_hash_stable(load_scene):
    first = draw(load_scene("scene_basic"), seed=1).tobytes()
    second = draw(load_scene("scene_basic"), seed=2).tobytes()
    assert first == second
    assert hashlib.sha256(first).hexdigest() == BASIC_HASH


def symbol_boxes(scene):
    plan = render._plan(scene)
    dot, fixture = render.DOT_RADIUS * plan.unit, render.FIXTURE_RADIUS * plan.unit
    boxes = [(x - dot, y - dot, x + dot, y + dot) for x, y in plan.dots]
    boxes += [(x - fixture, y - fixture, x + fixture, y + fixture) for x, y in plan.fixtures]
    boxes.append(render._box(plan.tank))
    boxes += [render._box(left + right) for _, (left, right) in plan.bowties]
    lw = scene["style"]["line_width"]
    return [(x0 - lw, y0 - lw, x1 + lw, y1 + lw) for x0, y0, x1, y1 in boxes]


def overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def test_label_boxes_avoid_pipes_symbols_and_each_other(load_scene, monkeypatch):
    monkeypatch.setattr(fonts, "load_font", lambda index, size: ImageFont.load_default(size))
    long_name = copy.deepcopy(load_scene("scene_overpass"))
    long_name["names"] = {"F2": "Upstairs laundry room"}
    near_tank = copy.deepcopy(load_scene("scene_basic"))
    near_tank["valves"][0]["edge"] = ["n0", "n1"]
    crowded = copy.deepcopy(load_scene("scene_basic"))
    crowded["valves"][0]["edge"] = ["n2", "n3"]
    crowded["names"] = {"F1": "Kitchen sink"}
    scenes = [load_scene("scene_basic"), load_scene("scene_overpass"), long_name]
    for scene in scenes + [near_tank, crowded]:
        nodes = render.node_pixels(scene)
        segments = [(nodes[a], nodes[b]) for a, b in scene["edges"]]
        segments += [(nodes[o["from"]], nodes[o["to"]]) for o in scene["overpasses"]]
        boxes = render.label_boxes(scene)
        for x0, y0, x1, y1 in boxes:
            for a, b in segments:
                for k in range(0, 201):
                    t = k / 200
                    p = (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
                    assert not (x0 <= p[0] <= x1 and y0 <= p[1] <= y1)
        for i, box in enumerate(boxes):
            assert not any(overlap(box, other) for other in boxes[i + 1 :])
            assert not any(overlap(box, symbol) for symbol in symbol_boxes(scene))


def test_valve_that_cannot_clear_an_overpass_is_rejected(load_scene):
    scene = copy.deepcopy(load_scene("scene_overpass"))
    scene["overpasses"] = [{"from": "n6", "to": "n5", "crosses": []}]
    scene["valves"][0]["edge"] = ["n4", "n5"]
    with pytest.raises(ValueError):
        draw(scene)


def test_valve_slides_along_edge_to_clear_shallow_overpass(load_scene):
    scene = copy.deepcopy(load_scene("scene_overpass"))
    scene["nodes"]["n8"] = [0, 1]
    scene["overpasses"] = [{"from": "n8", "to": "n3", "crosses": [["n1", "n6"], ["n2", "n4"]]}]
    scene["valves"][0]["edge"] = ["n2", "n3"]
    plan = render._plan(scene)
    nodes = plan.nodes
    overpass = (nodes["n8"], nodes["n3"])
    _, triangles = plan.bowties[0]
    box = render._box(triangles[0] + triangles[1])
    assert not render._hits(overpass, box)
    assert nodes["n2"][0] < box[0] and box[2] < nodes["n3"][0]
    draw(scene)


def test_names_add_text(load_scene):
    plain = load_scene("scene_basic")
    named = copy.deepcopy(plain)
    named["names"] = {"F1": "Kitchen sink"}
    assert draw(plain).tobytes() != draw(named).tobytes()
    plain_box = render.label_boxes(plain)[1]
    named_box = render.label_boxes(named)[1]
    assert named_box[2] - named_box[0] > plain_box[2] - plain_box[0]


def test_fonts_come_from_loader(load_scene, monkeypatch):
    calls = []
    monkeypatch.setattr(
        fonts,
        "load_font",
        lambda index, size: calls.append((index, size)) or ImageFont.load_default(),
    )
    draw(load_scene("scene_basic"))
    assert calls and all(index == 0 for index, _ in calls)
    assert len({size for _, size in calls}) == 1
