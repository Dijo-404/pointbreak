import math
from dataclasses import dataclass

from PIL import Image, ImageDraw, ImageFont

from pointbreak.families.circuit import crossing
from pointbreak.families.circuit.schema import Scene
from pointbreak.families.pipenet import fonts
from pointbreak.families.pipenet.render import _box, _hits, _overlap, _square

INK = (20, 20, 20)
SCALE = 3
LABEL_FRACTION = 0.03
LABEL_GAPS = (6, 14, 22, 30)
MIN_LABEL_PX = 20
DOT_RADIUS = 0.08
LAMP_RADIUS = 0.2
CONTACT_RADIUS = 0.06
CONTACT_OFFSET = 0.22
LEVER_LENGTH = 0.46
LEVER_ANGLE = math.radians(35)
HOP_RADIUS = 0.15
PLATE_GAP = 0.07
PLATE_LONG = 0.26
PLATE_SHORT = 0.15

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
    hops: list[Point]
    dots: list[Point]
    lamps: list[Point]
    switches: list[tuple[Point, Point, Point, bool]]
    plates: list[tuple[Segment, int]]
    anchors: dict[str, Box]
    labels: list[tuple[str, Point, Box]]


def _axis(a: Point, b: Point) -> tuple[Point, Point]:
    length = math.hypot(b[0] - a[0], b[1] - a[1])
    along = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
    return along, (along[1], -along[0])


def _at(origin: Point, along: Point, across: Point, s: float, t: float) -> Point:
    return (
        origin[0] + s * along[0] + t * across[0],
        origin[1] + s * along[1] + t * across[1],
    )


def _plan(scene: dict, long_side: int) -> Plan:
    sc = Scene.model_validate(scene)
    unit = long_side / (max(sc.grid) + 1)
    size = (round((sc.grid[0] + 1) * unit), round((sc.grid[1] + 1) * unit))
    nodes = {n: ((x + 1) * unit, (y + 1) * unit) for n, (x, y) in sc.nodes.items()}
    font = fonts.load_font(sc.style.font, round(LABEL_FRACTION * long_side))
    lw = sc.style.line_width

    lamp_edges = {frozenset(edge): label for label, edge in sc.fixtures.items()}
    switch_edges = {frozenset(v.edge): v for v in sc.valves}
    battery = frozenset(sc.battery)

    segments: list[Segment] = []
    lamps: list[Point] = []
    switches = []
    plates = []
    obstacles: list[Box] = []
    anchors: dict[str, Box] = {}
    for a, b in sc.edges:
        pa, pb = nodes[a], nodes[b]
        key = frozenset((a, b))
        mid = ((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2)
        if key in lamp_edges:
            segments.append((pa, pb))
            lamps.append(mid)
            r = LAMP_RADIUS * unit
            box = _box(_square(mid, (r, r)))
            anchors[lamp_edges[key]] = box
            obstacles.append(box)
        elif key in switch_edges:
            along, across = _axis(pa, pb)
            if across[1] > 0 or (across[1] == 0 and across[0] < 0):
                across = (-across[0], -across[1])
            ca = _at(mid, along, across, -CONTACT_OFFSET * unit, 0)
            cb = _at(mid, along, across, CONTACT_OFFSET * unit, 0)
            reach = LEVER_LENGTH * unit
            raised = _at(
                ca, along, across, reach * math.cos(LEVER_ANGLE), reach * math.sin(LEVER_ANGLE)
            )
            closed = switch_edges[key].closed
            segments += [(pa, ca), (cb, pb)]
            switches.append((ca, cb, cb if closed else raised, closed))
            ring = CONTACT_RADIUS * unit
            box = _box([*_square(ca, (ring, ring)), *_square(cb, (ring, ring)), raised])
            anchors[switch_edges[key].label] = box
            obstacles.append(box)
        elif key == battery:
            along, across = _axis(pa, pb)
            long_at = _at(mid, along, across, -PLATE_GAP * unit, 0)
            short_at = _at(mid, along, across, PLATE_GAP * unit, 0)
            segments += [(pa, long_at), (short_at, pb)]
            for centre, half, extra in ((long_at, PLATE_LONG, 1), (short_at, PLATE_SHORT, 3)):
                ends = (
                    _at(centre, along, across, 0, half * unit),
                    _at(centre, along, across, 0, -half * unit),
                )
                plates.append((ends, extra))
            box = _box([p for ends, _ in plates for p in ends])
            anchors["BAT"] = box
            obstacles.append(box)
        else:
            segments.append((pa, pb))

    hops = [((point[0] + 1) * unit, (point[1] + 1) * unit) for point, _, _ in crossing.find(scene)]
    hop_r = HOP_RADIUS * unit
    obstacles += [_box(_square(p, (hop_r + lw, hop_r + lw))) for p in hops]

    degree = {n: 0 for n in sc.nodes}
    for a, b in sc.edges:
        degree[a] += 1
        degree[b] += 1
    dots = [nodes[n] for n in sorted(degree) if degree[n] >= 3]
    dot_r = DOT_RADIUS * unit
    obstacles += [_box(_square(p, (dot_r, dot_r))) for p in dots]

    draw = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    pad = lw + 2
    placed: list[tuple[str, Point, Box]] = []
    order = [
        "BAT",
        *sorted(sc.fixtures, key=_number),
        *sorted((v.label for v in sc.valves), key=_number),
    ]
    for text in order:
        left, top, right, bottom = draw.textbbox((0, 0), text, font=font)
        spot = _spot(
            text,
            (right - left, bottom - top),
            size,
            anchors,
            segments,
            obstacles,
            [p[2] for p in placed],
            pad,
        )
        if spot is None:
            raise ValueError(f"no clear spot for label {text}")
        placed.append((text, (spot[0] - left, spot[1] - top), spot))

    return Plan(
        size, unit, font, nodes, segments, hops, dots, lamps, switches, plates, anchors, placed
    )


def _distance(a: Box, b: Box) -> float:
    return math.hypot(max(a[0] - b[2], b[0] - a[2], 0), max(a[1] - b[3], b[1] - a[3], 0))


def _spot(
    text: str,
    extent: tuple[int, int],
    size: tuple[int, int],
    anchors: dict[str, Box],
    segments: list[Segment],
    obstacles: list[Box],
    placed: list[Box],
    pad: int,
) -> Box | None:
    w, h = extent
    x0, y0, x1, y1 = anchors[text]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    rivals = [box for name, box in anchors.items() if name != text]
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
            grown = (box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad)
            if box[0] < 0 or box[1] < 0 or box[2] > size[0] or box[3] > size[1]:
                continue
            if any(_hits(seg, grown) for seg in segments):
                continue
            if any(_overlap(grown, o) for o in obstacles) or any(_overlap(box, p) for p in placed):
                continue
            own = _distance(box, anchors[text])
            if any(_distance(box, rival) <= own for rival in rivals):
                continue
            return box
    return None


def _number(label: str) -> int:
    return int(label[1:])


def label_boxes(scene: dict, long_side: int) -> list[Box]:
    return [box for _, _, box in _plan(scene, long_side).labels]


def label_problems(scene: dict, long_side: int) -> list[str]:
    try:
        plan = _plan(scene, long_side)
    except ValueError as err:
        return [str(err)]
    problems = []
    pad = Scene.model_validate(scene).style.line_width + 2
    for i, (text, _, box) in enumerate(plan.labels):
        grown = (box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad)
        if box[0] < 0 or box[1] < 0 or box[2] > plan.size[0] or box[3] > plan.size[1]:
            problems.append(f"label {text} leaves the image")
        if box[3] - box[1] < MIN_LABEL_PX * 0.6:
            problems.append(f"label {text} is too small")
        if any(_hits(seg, grown) for seg in plan.segments):
            problems.append(f"label {text} touches a wire")
        if any(_overlap(box, other[2]) for other in plan.labels[i + 1 :]):
            problems.append(f"label {text} overlaps another label")
        own = _distance(box, plan.anchors[text])
        if any(_distance(box, a) <= own for name, a in plan.anchors.items() if name != text):
            problems.append(f"label {text} sits nearer another component")
    return problems


def _run(draw: ImageDraw.ImageDraw, seg: Segment, hops: list[Point], lw: int, r: float) -> None:
    (x1, y1), (x2, y2) = seg
    width = lw * SCALE
    if y1 != y2:
        draw.line([(x1 * SCALE, y1 * SCALE), (x2 * SCALE, y2 * SCALE)], fill=INK, width=width)
        return
    lo, hi = sorted((x1, x2))
    cursor = lo
    for hx in sorted(x for x, y in hops if y == y1 and lo < x < hi):
        draw.line(
            [(cursor * SCALE, y1 * SCALE), ((hx - r) * SCALE, y1 * SCALE)], fill=INK, width=width
        )
        outer = (r + lw / 2) * SCALE
        cx, cy = hx * SCALE, y1 * SCALE
        draw.arc((cx - outer, cy - outer, cx + outer, cy + outer), 180, 360, fill=INK, width=width)
        cursor = hx + r
    draw.line([(cursor * SCALE, y1 * SCALE), (hi * SCALE, y1 * SCALE)], fill=INK, width=width)


def draw_clean(scene: dict, long_side: int) -> Image.Image:
    sc = Scene.model_validate(scene)
    plan = _plan(scene, long_side)
    tint, lw = sc.style.tint, sc.style.line_width
    big = Image.new("RGB", (plan.size[0] * SCALE, plan.size[1] * SCALE), tint)
    draw = ImageDraw.Draw(big)
    width = lw * SCALE

    def scaled(p: Point) -> Point:
        return (p[0] * SCALE, p[1] * SCALE)

    def circle(centre: Point, r: float, fill, outline=None) -> None:
        x, y = scaled(centre)
        draw.ellipse(
            (x - r * SCALE, y - r * SCALE, x + r * SCALE, y + r * SCALE),
            fill=fill,
            outline=outline,
            width=width,
        )

    hop_r = HOP_RADIUS * plan.unit
    for seg in plan.segments:
        _run(draw, seg, plan.hops, lw, hop_r)
    for p in plan.nodes.values():
        circle(p, lw / 2, INK)

    for ends, extra in plan.plates:
        draw.line([scaled(ends[0]), scaled(ends[1])], fill=INK, width=(lw + extra) * SCALE)

    lamp_r = LAMP_RADIUS * plan.unit
    reach = lamp_r * math.sqrt(0.5)
    for x, y in plan.lamps:
        circle((x, y), lamp_r, tint, INK)
        for sx in (-1, 1):
            draw.line(
                [scaled((x - reach, y - sx * reach)), scaled((x + reach, y + sx * reach))],
                fill=INK,
                width=width,
            )

    ring = CONTACT_RADIUS * plan.unit
    for ca, cb, tip, _ in plan.switches:
        draw.line([scaled(ca), scaled(tip)], fill=INK, width=(lw + 2) * SCALE)
        for contact in (ca, cb):
            circle(contact, ring, tint, INK)

    dot_r = DOT_RADIUS * plan.unit
    for p in plan.dots:
        circle(p, dot_r, INK)

    img = big.reduce(SCALE)
    out = ImageDraw.Draw(img)
    for text, origin, _ in plan.labels:
        out.text(origin, text, fill=INK, font=plan.font)
    return img
