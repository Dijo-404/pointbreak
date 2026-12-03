import io

from PIL import Image

from pointbreak.harness.image import blank_like, prepare


def test_prepare_scales_long_side_and_keeps_ratio():
    image = Image.new("RGB", (400, 100), (10, 20, 30))
    decoded = Image.open(io.BytesIO(prepare(image, 1024)))
    assert decoded.format == "PNG"
    assert decoded.size == (1024, 256)


def test_prepare_is_byte_identical_across_calls():
    image = Image.effect_mandelbrot((300, 200), (-3, -2.5, 2, 2.5), 100)
    assert prepare(image, 512) == prepare(image, 512)


def test_prepare_keeps_tiny_side_at_least_one_pixel():
    image = Image.new("RGB", (4000, 1), (0, 0, 0))
    decoded = Image.open(io.BytesIO(prepare(image, 100)))
    assert decoded.size == (100, 1)


def test_blank_like_is_white_rgb_of_same_size():
    image = Image.new("RGBA", (37, 19), (1, 2, 3, 4))
    blank = blank_like(image)
    assert blank.mode == "RGB"
    assert blank.size == (37, 19)
    assert blank.getextrema() == ((255, 255), (255, 255), (255, 255))
