import hashlib
import io
import subprocess
import sys

import cv2
import numpy as np
import pytest
from PIL import Image

from pointbreak.families.pipenet import degrade as mod

SYNTHETIC = """
from PIL import Image, ImageDraw
img = Image.new("RGB", (320, 240), (250, 245, 235))
draw = ImageDraw.Draw(img)
for x in range(0, 320, 40):
    draw.line([(x, 0), (x + 90, 240)], fill=(20, 20, 20), width=3)
for y in range(0, 240, 30):
    draw.line([(0, y), (320, y + 15)], fill=(60, 60, 160), width=2)
"""


def synthetic_image() -> Image.Image:
    ns: dict = {}
    exec(SYNTHETIC, ns)
    return ns["img"]


def digest(img: Image.Image) -> str:
    return hashlib.sha256(img.tobytes()).hexdigest()


def run(d: float, seed: int = 7) -> Image.Image:
    return mod.degrade(synthetic_image(), d, np.random.default_rng(seed))


def laplacian_variance(img: Image.Image) -> float:
    gray = cv2.cvtColor(np.asarray(img), cv2.COLOR_RGB2GRAY)
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())


def jpeg_size(img: Image.Image) -> int:
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=95)
    return buf.tell()


def test_zero_degradation_returns_identical_copy():
    src = synthetic_image()
    rng = np.random.default_rng(1)
    state = rng.bit_generator.state
    out = mod.degrade(src, 0.0, rng)
    assert out is not src
    assert np.array_equal(np.asarray(out), np.asarray(src))
    assert rng.bit_generator.state == state


@pytest.mark.parametrize("d", [-0.01, 1.01, float("nan")])
def test_out_of_range_degradation_raises(d):
    with pytest.raises(ValueError):
        mod.degrade(synthetic_image(), d, np.random.default_rng(0))


def test_same_seed_gives_identical_arrays():
    a = np.asarray(run(0.7, seed=3))
    b = np.asarray(run(0.7, seed=3))
    assert np.array_equal(a, b)


def test_different_seed_changes_glare_and_warp():
    assert not np.array_equal(np.asarray(run(0.7, seed=3)), np.asarray(run(0.7, seed=4)))


def test_same_seed_gives_same_hash_in_a_new_process():
    script = SYNTHETIC + (
        "\nimport hashlib\n"
        "import numpy as np\n"
        "from pointbreak.families.pipenet.degrade import degrade\n"
        "out = degrade(img, 0.7, np.random.default_rng(3))\n"
        "print(hashlib.sha256(out.tobytes()).hexdigest())\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", script], capture_output=True, text=True, check=True
    )
    assert result.stdout.strip() == digest(run(0.7, seed=3))


def test_blur_lowers_laplacian_variance_and_jpeg_shrinks():
    clean, mid, full = run(0.0), run(0.5), run(1.0)
    assert laplacian_variance(clean) > laplacian_variance(mid) > laplacian_variance(full)
    assert jpeg_size(clean) > jpeg_size(mid) > jpeg_size(full)


def test_steps_run_in_fixed_order(monkeypatch):
    calls = []

    def recorder(name):
        original = getattr(mod, name)

        def wrapped(*args, **kwargs):
            calls.append(name)
            return original(*args, **kwargs)

        return wrapped

    for name in ("_blur", "_glare", "_warp", "_jpeg"):
        monkeypatch.setattr(mod, name, recorder(name))
    mod.degrade(synthetic_image(), 0.5, np.random.default_rng(0))
    assert calls == ["_blur", "_glare", "_warp", "_jpeg"]


def test_jpeg_quality_follows_degradation(monkeypatch):
    qualities = []
    original_save = Image.Image.save

    def capture(self, fp, format=None, **kwargs):
        if format == "JPEG":
            qualities.append(kwargs["quality"])
        return original_save(self, fp, format=format, **kwargs)

    monkeypatch.setattr(Image.Image, "save", capture)
    for d in (0.5, 1.0):
        run(d)
    assert qualities == [65, 35]


def test_output_is_rgb_with_input_size():
    src = Image.new("RGB", (123, 77), (200, 10, 10))
    for d in (0.0, 0.3, 1.0):
        out = mod.degrade(src, d, np.random.default_rng(5))
        assert out.size == src.size
        assert out.mode == "RGB"


@pytest.mark.parametrize("d", [0.3, 1.0])
def test_blur_uses_sigma_from_degradation(d):
    arr = np.asarray(synthetic_image())
    expected = cv2.GaussianBlur(arr, (0, 0), 2.5 * d)
    assert np.array_equal(mod._blur(arr, d), expected)


@pytest.mark.parametrize("d", [0.4, 1.0])
def test_glare_alpha_and_radius(d):
    h, w = 120, 200
    arr = np.zeros((h, w, 3), dtype=np.uint8)
    twin = np.random.default_rng(11)
    cx, cy = twin.uniform(0, w), twin.uniform(0, h)
    out = mod._glare(arr, d, np.random.default_rng(11)).astype(float)
    peak = out[min(int(round(cy)), h - 1), min(int(round(cx)), w - 1)]
    assert np.allclose(peak, 255 * 0.6 * d, atol=3)
    ys, xs = np.mgrid[0:h, 0:w]
    far = np.hypot(xs - cx, ys - cy) > 0.5 * max(h, w)
    assert far.any()
    assert not out[far].any()


@pytest.mark.parametrize("d", [0.5, 1.0])
def test_warp_shifts_corners_within_bound(monkeypatch, d):
    h, w = 90, 160
    seen = {}
    original = cv2.getPerspectiveTransform

    def capture(src, dst, *args):
        seen["src"], seen["dst"] = src, dst
        return original(src, dst, *args)

    monkeypatch.setattr(mod.cv2, "getPerspectiveTransform", capture)
    mod._warp(np.zeros((h, w, 3), dtype=np.uint8), d, np.random.default_rng(2))
    shift = seen["dst"] - seen["src"]
    bound = 0.08 * d * np.float32([w, h])
    assert np.all(np.abs(shift) <= bound + 1e-4)
    expected = np.random.default_rng(2).uniform(-1.0, 1.0, size=(4, 2)) * bound
    assert np.allclose(shift, expected, atol=1e-3)
