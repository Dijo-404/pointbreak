from PIL import Image


def prepare(image: Image.Image, long_side: int) -> bytes:
    raise NotImplementedError


def blank_like(image: Image.Image) -> Image.Image:
    raise NotImplementedError
