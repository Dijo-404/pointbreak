import hashlib
import re
from pathlib import Path

import pytest
from PIL import ImageFont

from pointbreak.families.pipenet import fonts
from pointbreak.families.pipenet.fonts import FONT_FILES, load_font

FONT_DIR = Path(fonts.__file__).resolve().parents[4] / "assets" / "fonts"
LICENSES = FONT_DIR / "LICENSES.md"
GLYPHS = "FVPS0123456789"


def recorded_hashes():
    text = LICENSES.read_text(encoding="utf-8")
    return {
        name: re.search(rf"\| {re.escape(name)} \|.*?([0-9a-f]{{64}}) \|$", text, re.M).group(1)
        for name in FONT_FILES
    }


@pytest.mark.parametrize("index", [0, 1, 2])
def test_load_font_returns_freetype_font(index):
    assert isinstance(load_font(index, 16), ImageFont.FreeTypeFont)


def test_repeated_calls_return_cached_object():
    assert load_font(1, 14) is load_font(1, 14)


@pytest.mark.parametrize("index", [-1, 3])
def test_index_outside_range_raises_value_error(index):
    with pytest.raises(ValueError):
        load_font(index, 16)


def test_loading_ignores_working_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    load_font.cache_clear()
    assert isinstance(load_font(2, 17), ImageFont.FreeTypeFont)


def test_font_files_match_recorded_sha256():
    expected = recorded_hashes()
    for name in FONT_FILES:
        digest = hashlib.sha256((FONT_DIR / name).read_bytes()).hexdigest()
        assert digest == expected[name], name


def test_font_directory_holds_exactly_the_bundled_files():
    shipped = sorted(p.name for p in FONT_DIR.glob("*.ttf"))
    assert shipped == sorted(FONT_FILES)


@pytest.mark.parametrize("index", [0, 1, 2])
def test_each_label_glyph_is_drawn_by_the_font(index):
    font = load_font(index, 16)
    # A private-use codepoint renders .notdef, which Pillow also uses for any missing glyph.
    notdef = bytes(font.getmask("\U000F0000"))
    for char in GLYPHS:
        left, top, right, bottom = font.getbbox(char)
        assert right > left and bottom > top, (index, char)
        assert bytes(font.getmask(char)) != notdef, (index, char)
