import importlib
import pkgutil

from typer.testing import CliRunner

import pointbreak
from pointbreak.cli import app


def test_every_module_imports():
    for info in pkgutil.walk_packages(pointbreak.__path__, "pointbreak."):
        importlib.import_module(info.name)


def test_cli_lists_commands():
    result = CliRunner().invoke(app, ["--help"])
    assert result.exit_code == 0
    for command in ("sample", "pilot", "search", "fit", "emit", "validate", "report"):
        assert command in result.output
