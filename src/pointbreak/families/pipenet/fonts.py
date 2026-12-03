from functools import cache
from pathlib import Path

from PIL import ImageFont

FONT_FILES = ("DejaVuSans.ttf", "DejaVuSansMono.ttf", "DejaVuSerif.ttf")
# parents[4] is the repository root, so the path never depends on the working directory.
FONT_DIR = Path(__file__).resolve().parents[4] / "assets" / "fonts"


@cache
def load_font(index: int, size: int) -> ImageFont.FreeTypeFont:
    if not 0 <= index < len(FONT_FILES):
        raise ValueError(f"font index must be 0 to 2, got {index}")
    return ImageFont.truetype(FONT_DIR / FONT_FILES[index], size)
