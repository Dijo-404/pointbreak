import cv2
import numpy as np
import pytest
from PIL import Image, ImageDraw

from pointbreak.families.pipenet import degrade as mod
from pointbreak.families.pipenet import render

TINT = (250, 246, 238)
MARGIN = 2
LEVELS = (0.5, 0.8, 1.0)


def dark(img: Image.Image) -> np.ndarray:
    diff = np.abs(np.asarray(img, dtype=int) - np.array(TINT))
    return diff.max(axis=2) > 80


def bounds(mask: np.ndarray) -> tuple[int, int, int, int]:
    ys, xs = np.nonzero(mask)
    return xs.min(), ys.min(), xs.max(), ys.max()


def assert_inside(img: Image.Image) -> None:
    x0, y0, x1, y1 = bounds(dark(img))
    assert x0 >= MARGIN and y0 >= MARGIN
    assert x1 <= img.width - 1 - MARGIN and y1 <= img.height - 1 - MARGIN


def corner_blocks(size=(400, 300), side=24) -> Image.Image:
    img = Image.new("RGB", size, TINT)
    draw = ImageDraw.Draw(img)
    w, h = size
    for x in (0, w - side):
        for y in (0, h - side):
            draw.rectangle((x, y, x + side - 1, y + side - 1), fill=(0, 0, 0))
    return img


@pytest.fixture
def warp_only(monkeypatch):
    monkeypatch.setattr(mod, "_blur", lambda arr, d: arr)
    monkeypatch.setattr(mod, "_glare", lambda arr, d, rng: arr)


@pytest.mark.parametrize("d", LEVELS)
def test_content_flush_with_the_edges_survives_the_warp(warp_only, d):
    src = corner_blocks()
    for seed in range(40):
        out = mod.degrade(src, d, np.random.default_rng(seed))
        assert_inside(out)
        count, _, stats, _ = cv2.connectedComponentsWithStats(dark(out).astype(np.uint8))
        assert count == 5, seed
        assert stats[1:, cv2.CC_STAT_AREA].min() > 0.3 * 24 * 24, seed


@pytest.mark.parametrize("d", LEVELS)
@pytest.mark.parametrize("name", ["scene_basic", "scene_overpass"])
def test_fixture_renders_stay_inside_the_canvas(load_scene, warp_only, name, d):
    clean = render.draw_clean(load_scene(name), np.random.default_rng(0))
    for seed in range(40):
        out = mod.degrade(clean, d, np.random.default_rng(seed))
        assert out.size == clean.size
        assert_inside(out)


@pytest.mark.parametrize("d", LEVELS)
def test_blurred_content_stays_off_the_edges(d):
    src = corner_blocks()
    for seed in range(40):
        out = mod.degrade(src, d, np.random.default_rng(seed))
        assert_inside(out)


def test_content_that_already_fits_is_warped_as_before():
    img = Image.new("RGB", (400, 300), TINT)
    ImageDraw.Draw(img).rectangle((150, 110, 250, 190), fill=(0, 0, 0))
    arr = np.asarray(img)
    box = mod._content_box(img, 1.0)
    fitted = mod._warp(arr, 1.0, np.random.default_rng(3), box)
    assert np.array_equal(fitted, mod._warp(arr, 1.0, np.random.default_rng(3)))


def test_blank_image_has_no_content_box():
    assert mod._content_box(Image.new("RGB", (40, 30), TINT), 1.0) is None
    out = mod.degrade(Image.new("RGB", (40, 30), TINT), 1.0, np.random.default_rng(0))
    assert out.size == (40, 30)


def test_zero_degradation_is_identical(load_scene):
    clean = render.draw_clean(load_scene("scene_basic"), np.random.default_rng(0))
    out = mod.degrade(clean, 0.0, np.random.default_rng(0))
    assert out.tobytes() == clean.tobytes()
