import json
import re
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

PLACEHOLDER = re.compile(r"\{\{\s*([^{}]+?)\s*\}\}")
PERCENT = {"accuracy", "formal", "casual", "wilson"}
POINTS = {"gap", "ci95"}
WHOLE = {"natural", "natural_ci95"}
FITS = WHOLE | {"status"}


class ScriptValueError(ValueError):
    pass


def _source(stem: str, path: list[str], reports: Path, runs: Path) -> tuple[Path, list[str]]:
    if stem == "fits":
        return runs / path[0] / path[1] / "fits.json", path[2:]
    return reports / f"{stem}.json", path


def _whole(value, scale: int = 1) -> int:
    return int((Decimal(str(value)) * scale).to_integral_value(ROUND_HALF_UP))


def _format(value, key: str) -> str:
    if isinstance(value, bool):
        raise TypeError("boolean")
    if isinstance(value, str):
        return value.replace("_", " ")
    if key in PERCENT:
        return f"{_whole(value, 100)}%"
    if isinstance(value, int):
        return str(value)
    if key in POINTS:
        return f"{value * 100:.1f}"
    if key in WHOLE:
        return str(_whole(value))
    raise TypeError(f"no format for {key}")


def render_script(
    template: Path, reports: Path = Path("reports"), runs: Path = Path("runs")
) -> str:
    loaded: dict[Path, object] = {}

    def fill(match: re.Match) -> str:
        name = match.group(1)
        stem, *path = name.split(".")
        if stem == "fits" and len(path) < 3:
            raise ScriptValueError(f"{{{{{name}}}}} needs fits.<run>.<alias>.<path>")
        file, path = _source(stem, path, reports, runs)
        if file not in loaded:
            if not file.exists():
                raise ScriptValueError(f"{{{{{name}}}}}: missing file {file}")
            loaded[file] = json.loads(file.read_text())
        node = loaded[file]
        try:
            for part in path:
                node = node[int(part)] if isinstance(node, list) else node[part]
            if node is None:
                raise TypeError("null")
            key = next(p for p in reversed(path) if not p.isdigit())
            if stem == "fits" and key not in FITS:
                raise TypeError(f"fits key {key} is not natural, natural_ci95 or status")
            return _format(node, key)
        except (KeyError, IndexError, ValueError, TypeError, StopIteration) as err:
            raise ScriptValueError(f"{{{{{name}}}}} in {file}: {err!r}") from err

    text = PLACEHOLDER.sub(fill, template.read_text())
    if "{{" in text or "}}" in text:
        raise ScriptValueError(f"unfilled placeholder left in {template}")
    return text
