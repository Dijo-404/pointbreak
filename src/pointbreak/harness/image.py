from PIL import Image

from ..io import png_bytes


def prepare(image: Image.Image, long_side: int) -> bytes:
    w, h = image.size
    scale = long_side / max(w, h)
    size = (max(1, round(w * scale)), max(1, round(h * scale)))
    return png_bytes(image.resize(size, Image.Resampling.LANCZOS))


def blank_like(image: Image.Image) -> Image.Image:
    return Image.new("RGB", image.size, (255, 255, 255))
