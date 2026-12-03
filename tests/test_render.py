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
BASIC_HASH = "9e1ba76706d9975ed4348ca6b48d9a056e361dae40b8c6d3c3b30bf6b49ec110"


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
    scene = copy.deepcopy(load_scene("scene_overpass"))
    scene["fixtures"] = {"F1": "n5", "F2": "n7"}
    n3 = render.node_pixels(scene)["n3"]
    img = draw(scene)
    assert at(img, near(n3, 0.05, -0.05)) == INK


def test_crossing_has_no_dot(load_scene):
    scene = copy.deepcopy(load_scene("scene_overpass"))
    scene["valves"] = []
    nodes = render.node_pixels(scene)
    cross = ((nodes["n2"][0]), (nodes["n2"][1] + nodes["n4"][1]) / 2)
    img = draw(scene)
    assert at(img, cross) == INK
    lines = [(nodes["n2"], nodes["n4"]), (nodes["n3"], nodes["n6"])]
    for k in range(16):
        angle = 2 * math.pi * k / 16
        p = (cross[0] + 0.12 * UNIT * math.cos(angle), cross[1] + 0.12 * UNIT * math.sin(angle))
        if all(segment_distance(p, a, b) > 4 for a, b in lines):
            assert at(img, p) == TINT


def test_closed_and_open_bowties_differ(load_scene):
    scene = load_scene("scene_basic")
    nodes = render.node_pixels(scene)
    img = draw(scene)
    closed_mid = ((nodes["n2"][0]), (nodes["n2"][1] + nodes["n4"][1]) / 2)
    open_mid = ((nodes["n1"][0]), (nodes["n1"][1] + nodes["n6"][1]) / 2)
    assert at(img, (closed_mid[0], closed_mid[1] + 0.15 * UNIT)) == INK
    assert at(img, (open_mid[0], open_mid[1] + 0.15 * UNIT)) == TINT


def test_render_is_hash_stable(load_scene):
    first = draw(load_scene("scene_basic"), seed=1).tobytes()
    second = draw(load_scene("scene_basic"), seed=2).tobytes()
    assert first == second
    assert hashlib.sha256(first).hexdigest() == BASIC_HASH


def test_label_boxes_avoid_pipes(load_scene):
    for name in ("scene_basic", "scene_overpass"):
        scene = load_scene(name)
        nodes = render.node_pixels(scene)
        segments = [(nodes[a], nodes[b]) for a, b in scene["edges"]]
        segments += [(nodes[o["from"]], nodes[o["to"]]) for o in scene["overpasses"]]
        for x0, y0, x1, y1 in render.label_boxes(scene):
            for a, b in segments:
                for k in range(0, 201):
                    t = k / 200
                    p = (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
                    assert not (x0 <= p[0] <= x1 and y0 <= p[1] <= y1)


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
