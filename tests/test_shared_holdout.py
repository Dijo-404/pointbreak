import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_script():
    path = ROOT / "scripts" / "shared_holdout.py"
    spec = importlib.util.spec_from_file_location("shared_holdout", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_main_aliases_use_the_main_config_truncation():
    script = load_script()
    assert script.config_path("haiku") == ROOT / "config.yaml"
    assert script.config_path("luna") == ROOT / "config.yaml"
    assert script.config_path("gemma") == ROOT / "config.extra.yaml"
