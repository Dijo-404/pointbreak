from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from pointbreak.config import load_config
from pointbreak.families.pipenet import fonts
from pointbreak.families.pipenet.schema import Scene

INK = (20, 20, 20)
LABEL_FRACTION = 0.03
DOT_RADIUS = 0.08
FIXTURE_RADIUS = 0.2
TANK_HALF = (0.4, 0.275)
BOWTIE_LENGTH = 0.15
BOWTIE_HALF = 0.12
LABEL_GAPS = (6, 18, 30)
VALVE_SPOTS = (0.5, 0.4, 0.6, 0.3, 0.7, 0.25, 0.75)

Box = tuple[int, int, int, int]
Point = tuple[float, float]
Segment = tuple[Point, Point]


@dataclass
class Plan:
    size: tuple[int, int]
    unit: float
    font: ImageFont.ImageFont
    nodes: dict[str, Point]
    segments: list[Segment]
    dots: list[Point]
    bowties: list[tuple[bool, list[list[Point]]]]
    tank: list[Point]
    fixtures: list[Point]
    labels: list[tuple[str, Point, Box]]


def _hits(segment: Segment, box: Box) -> bool:
    (x1, y1), (x2, y2) = segment
    x0, y0, x3, y3 = box
    dx, dy = x2 - x1, y2 - y1
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, x1 - x0), (dx, x3 - x1), (-dy, y1 - y0), (dy, y3 - y1)):
        if p == 0:
            if q < 0:
                return False
            continue
        r = q / p
        if p < 0:
            if r > t1:
                return False
            t0 = max(t0, r)
        else:
            if r < t0:
                return False
            t1 = min(t1, r)
    return True


def _meet(a: Point, b: Point, p: Point, q: Point) -> float:
    ex, ey = b[0] - a[0], b[1] - a[1]
    ox, oy = q[0] - p[0], q[1] - p[1]
    return ((p[0] - a[0]) * oy - (p[1] - a[1]) * ox) / (ex * oy - ey * ox)


def _overlap(a: Box, b: Box) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _box(points: list[Point]) -> Box:
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return (round(min(xs)), round(min(ys)), round(max(xs)), round(max(ys)))


def _square(center: Point, half: Point) -> list[Point]:
    x, y = center
    hx, hy = half
    return [(x - hx, y - hy), (x + hx, y - hy), (x + hx, y + hy), (x - hx, y + hy)]


def _plan(scene: dict) -> Plan:
    s = Scene.model_validate(scene)
    long_side = load_config().settings.image_long_side
    unit = long_side / (max(s.grid) + 1)
    size = (round((s.grid[0] + 1) * unit), round((s.grid[1] + 1) * unit))
    nodes = {n: ((x + 1) * unit, (y + 1) * unit) for n, (x, y) in s.nodes.items()}
    font = fonts.load_font(s.style.font, round(LABEL_FRACTION * long_side))

    segments = [(nodes[a], nodes[b]) for a, b in s.edges]
    segments += [(nodes[o.from_], nodes[o.to]) for o in s.overpasses]

    degree = {n: 0 for n in s.nodes}
    for a, b in s.edges:
        degree[a] += 1
        degree[b] += 1
    ends = {n for o in s.overpasses for n in (o.from_, o.to)}
    for n in ends:
        degree[n] += 1
    dot_nodes = sorted(n for n in s.nodes if degree[n] >= 3 or n in ends)
    dots = [nodes[n] for n in dot_nodes]
    dot_r = DOT_RADIUS * unit

    obstacles = [_box(_square(p, (dot_r, dot_r))) for p in dots]
    bowties = []
    valve_labels = []
    for v in s.valves:
        (ax, ay), (bx, by) = nodes[v.edge[0]], nodes[v.edge[1]]
        length = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5
        dx, dy = (bx - ax) / length, (by - ay) / length
        px, py = -dy, dx
        mid = 0.5
        for o in s.overpasses:
            if v.edge in o.crosses or v.edge[::-1] in o.crosses:
                t = _meet(nodes[v.edge[0]], nodes[v.edge[1]], nodes[o.from_], nodes[o.to])
                mid = t / 2 if t >= 0.5 else (1 + t) / 2
        along, across = BOWTIE_LENGTH * unit, BOWTIE_HALF * unit
        lw = s.style.line_width
        for t in [mid, *VALVE_SPOTS]:
            cx, cy = ax + t * (bx - ax), ay + t * (by - ay)
            left = [
                (cx, cy),
                (cx - along * dx + across * px, cy - along * dy + across * py),
                (cx - along * dx - across * px, cy - along * dy - across * py),
            ]
            right = [
                (cx, cy),
                (cx + along * dx + across * px, cy + along * dy + across * py),
                (cx + along * dx - across * px, cy + along * dy - across * py),
            ]
            box = _box(left + right)
            grown = (box[0] - lw, box[1] - lw, box[2] + lw, box[3] + lw)
            if not any(_hits((nodes[o.from_], nodes[o.to]), grown) for o in s.overpasses):
                break
        else:
            raise ValueError(f"valve {v.label} cannot clear an overpass")
        bowties.append((v.closed, [left, right]))
        obstacles.append(box)
        valve_labels.append((v.label, box))

    tank = _square(nodes[s.source], (TANK_HALF[0] * unit, TANK_HALF[1] * unit))
    obstacles.append(_box(tank))

    fixture_r = FIXTURE_RADIUS * unit
    fixtures = []
    fixture_labels = []
    for label, node in sorted(s.fixtures.items()):
        center = nodes[node]
        circle = _box(_square(center, (fixture_r, fixture_r)))
        obstacles.append(circle)
        fixtures.append(center)
        text = f"{label} {s.names[label]}" if label in s.names else label
        fixture_labels.append((text, circle))

    draw = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    texts = [("SOURCE", _box(tank))] + fixture_labels + valve_labels
    pad = s.style.line_width + 2
    placed: list[tuple[str, Point, Box]] = []
    for text, anchor in texts:
        left, top, right, bottom = draw.textbbox((0, 0), text, font=font)
        spot = _find_spot(
            anchor,
            right - left,
            bottom - top,
            size,
            segments,
            obstacles,
            [p[2] for p in placed],
            pad,
        )
        if spot is None:
            raise ValueError(f"no clear spot for label {text}")
        placed.append((text, (spot[0] - left, spot[1] - top), spot))

    return Plan(size, unit, font, nodes, segments, dots, bowties, tank, fixtures, placed)


def _find_spot(anchor: Box, w: int, h: int, size, segments, obstacles, placed, pad) -> Box | None:
    x0, y0, x1, y1 = anchor
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    for gap in LABEL_GAPS:
        options = (
            (x1 + gap, cy - h / 2),
            (x0 - gap - w, cy - h / 2),
            (cx - w / 2, y0 - gap - h),
            (cx - w / 2, y1 + gap),
            (x1 + gap, y0 - gap - h),
            (x0 - gap - w, y0 - gap - h),
            (x1 + gap, y1 + gap),
            (x0 - gap - w, y1 + gap),
        )
        for ox, oy in options:
            box = (round(ox), round(oy), round(ox + w), round(oy + h))
            if box[0] < 0 or box[1] < 0 or box[2] > size[0] or box[3] > size[1]:
                continue
            grown = (box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad)
            if any(_hits(seg, grown) for seg in segments):
                continue
            if any(_overlap(grown, o) for o in obstacles):
                continue
            if any(_overlap(box, p) for p in placed):
                continue
            return box
    return None


def label_boxes(scene: dict) -> list[Box]:
    return [box for _, _, box in _plan(scene).labels]


def node_pixels(scene: dict) -> dict[str, Point]:
    return _plan(scene).nodes


def draw_clean(scene: dict, rng: np.random.Generator) -> Image.Image:
    s = Scene.model_validate(scene)
    plan = _plan(scene)
    tint, lw = s.style.tint, s.style.line_width
    img = Image.new("RGB", plan.size, tint)
    draw = ImageDraw.Draw(img)

    for a, b in plan.segments:
        draw.line([a, b], fill=INK, width=lw)

    for closed, triangles in plan.bowties:
        for tri in triangles:
            if closed:
                draw.polygon(tri, fill=INK)
            else:
                draw.polygon(tri, fill=tint)
                draw.line(tri + [tri[0]], fill=INK, width=lw)

    x0, y0, x1, y1 = _box(plan.tank)
    draw.rectangle((x0, y0, x1, y1), fill=tint, outline=INK, width=lw)
    water = y0 + (y1 - y0) * 0.35
    draw.line([(x0, water), (x1, water)], fill=INK, width=lw)

    fixture_r = FIXTURE_RADIUS * plan.unit
    for x, y in plan.fixtures:
        draw.ellipse(
            (x - fixture_r, y - fixture_r, x + fixture_r, y + fixture_r),
            fill=tint,
            outline=INK,
            width=lw,
        )

    # dots go after the tint-filled tank and fixtures so they stay visible
    dot_r = DOT_RADIUS * plan.unit
    for x, y in plan.dots:
        draw.ellipse((x - dot_r, y - dot_r, x + dot_r, y + dot_r), fill=INK)

    for text, origin, _ in plan.labels:
        draw.text(origin, text, fill=INK, font=plan.font)
    return img
