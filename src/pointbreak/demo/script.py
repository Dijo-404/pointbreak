import json
import re
from pathlib import Path

PLACEHOLDER = re.compile(r"\{\{\s*([^{}]+?)\s*\}\}")
PERCENT = {"accuracy", "formal", "casual", "wilson"}
POINTS = {"gap", "ci95"}
WHOLE = {"natural", "natural_ci95"}


class ScriptValueError(ValueError):
    pass


def _source(stem: str, path: list[str], reports: Path, runs: Path) -> tuple[Path, list[str]]:
    if stem == "fits":
        return runs / path[0] / path[1] / "fits.json", path[2:]
    return reports / f"{stem}.json", path


def _format(value, key: str) -> str:
    if isinstance(value, bool):
        raise TypeError("boolean")
    if isinstance(value, str):
        return value.replace("_", " ")
    if isinstance(value, int):
        return str(value)
    if key in PERCENT:
        return f"{round(value * 100)}%"
    if key in POINTS:
        return f"{value * 100:.1f}"
    if key in WHOLE:
        return str(round(value))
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
            return _format(node, key)
        except (KeyError, IndexError, ValueError, TypeError, StopIteration) as err:
            raise ScriptValueError(f"{{{{{name}}}}} in {file}: {err!r}") from err

    text = PLACEHOLDER.sub(fill, template.read_text())
    if "{{" in text or "}}" in text:
        raise ScriptValueError(f"unfilled placeholder left in {template}")
    return text
