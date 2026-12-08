import json
import re
import subprocess
from pathlib import Path

import httpx
import pytest

from pointbreak.demo import mux as mux_module
from pointbreak.demo import narrate as narrate_module
from pointbreak.demo.mux import mux
from pointbreak.demo.narrate import MODEL_ID, VOICE_ID, narrate
from pointbreak.demo.script import ScriptValueError, render_script

TEMPLATE = Path(__file__).parent.parent / "demo" / "script.md"

ARM = {"n": 30, "accuracy": 0.5, "wilson": [0.33, 0.67]}
REPORTS = {
    "ablation": {
        "vision": {"haiku": ARM, "luna": ARM},
        "text": {"haiku": {**ARM, "accuracy": 0.9}, "luna": {**ARM, "accuracy": 0.87}},
        "code": {"codex": {**ARM, "accuracy": 1.0}},
    },
    "phrasing": {
        alias: {"formal": 0.6, "casual": 0.533, "gap": 0.0667, "ci95": [-0.02, 0.153],
                "p_value": 0.2, "per_template": {}}
        for alias in ("haiku", "luna")
    },
    "attribution": {"haiku": {"crossing_as_joint": {"count": 7, "task_ids": []}}},
    "answer_check": {"checked": 80, "ok": True},
    "mutation": {"total": 12, "killed": 12},
    "comparison": {
        "rows": [
            {"primary_pointbreak": {"natural": 24.0}},
            {"primary_pointbreak": {"natural": 16.0}},
            {"shared_holdout": {"accuracy": 0.61}},
            {"primary_pointbreak": {"natural": 14.0}},
        ]
    },
}
POINT = {
    "natural": 52.02,
    "natural_ci95": [38.6, 70.5],
    "ci95": [0.3, 0.5],
    "status": "out_of_range",
}


def write_fixtures(root: Path) -> tuple[Path, Path]:
    reports, runs = root / "reports", root / "runs"
    reports.mkdir()
    for stem, data in REPORTS.items():
        (reports / f"{stem}.json").write_text(json.dumps(data))
    for alias in ("haiku", "luna"):
        (runs / "main" / alias).mkdir(parents=True)
        fits = {"model": alias, "pointbreaks": [POINT, {**POINT, "natural": 38.5}]}
        (runs / "main" / alias / "fits.json").write_text(json.dumps(fits))
    return reports, runs


def test_template_length_and_numbers():
    text = TEMPLATE.read_text()
    assert 225 <= len(text.split()) <= 300
    assert not re.search(r"\d", re.sub(r"\{\{[^{}]*\}\}", "", text))


def test_render(tmp_path):
    reports, runs = write_fixtures(tmp_path)
    text = render_script(TEMPLATE, reports, runs)
    assert "{{" not in text and "}}" not in text
    assert "that point is 52 pipes, with a ninety-five percent interval from 39 to 71" in text
    assert "For Luna it is 52 pipes, from 39 to 71" in text
    assert "reproduces all 80 stored answers" in text
    assert "We also planted 12 wrong solvers, and the checks caught 12" in text
    assert "Gemini, Gemma and Llama four reach their fifty percent points" in text
    assert "at 24, 16 and 14 pipes" in text
    assert "Haiku gets 61% right" in text


def test_render_deterministic(tmp_path):
    reports, runs = write_fixtures(tmp_path)
    assert render_script(TEMPLATE, reports, runs) == render_script(TEMPLATE, reports, runs)


@pytest.mark.parametrize(
    "body, match",
    [
        ("{{missing.haiku.accuracy}}", "missing.json"),
        ("{{ablation.vision.opus.accuracy}}", "ablation.json"),
        ("{{ablation.vision.haiku.wilson.5}}", "ablation.json"),
        ("{{fits.main.gpt.pointbreaks.0.natural}}", "fits.json"),
        ("{{phrasing.haiku.p_value}}", "phrasing.json"),
    ],
)
def test_missing_raises(tmp_path, body, match):
    reports, runs = write_fixtures(tmp_path)
    template = tmp_path / "t.md"
    template.write_text(body)
    with pytest.raises(ScriptValueError, match=match):
        render_script(template, reports, runs)


def test_fits_display_keys_only(tmp_path):
    reports, runs = write_fixtures(tmp_path)
    template = tmp_path / "t.md"
    template.write_text("{{fits.main.haiku.pointbreaks.0.ci95.0}}")
    with pytest.raises(ScriptValueError, match="not natural"):
        render_script(template, reports, runs)


def test_int_proportions(tmp_path):
    reports, runs = write_fixtures(tmp_path)
    ablation = {"vision": {"haiku": {"accuracy": 1}, "luna": {"accuracy": 0}}}
    (reports / "ablation.json").write_text(json.dumps(ablation))
    template = tmp_path / "t.md"
    template.write_text("{{ablation.vision.haiku.accuracy}} {{ablation.vision.luna.accuracy}}")
    assert render_script(template, reports, runs) == "100% 0%"


def test_null_raises(tmp_path):
    reports, runs = write_fixtures(tmp_path)
    (reports / "ablation.json").write_text(json.dumps({"vision": {"haiku": {"accuracy": None}}}))
    template = tmp_path / "t.md"
    template.write_text("{{ablation.vision.haiku.accuracy}}")
    with pytest.raises(ScriptValueError, match=r"ablation\.vision\.haiku\.accuracy"):
        render_script(template, reports, runs)


def test_leftover_raises(tmp_path):
    reports, runs = write_fixtures(tmp_path)
    template = tmp_path / "t.md"
    template.write_text("{{ broken")
    with pytest.raises(ScriptValueError):
        render_script(template, reports, runs)


def mock_client(monkeypatch, status: int, seen: list):
    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(status, content=b"ID3mp3")

    monkeypatch.setattr(
        narrate_module, "_client", lambda: httpx.Client(transport=httpx.MockTransport(handle))
    )


def test_narrate(tmp_path, monkeypatch):
    monkeypatch.setenv("ELEVENLABS_API_KEY", "k")
    seen = []
    mock_client(monkeypatch, 200, seen)
    out = tmp_path / "out" / "voice.mp3"
    assert narrate("hello", out) == out
    assert out.read_bytes() == b"ID3mp3"
    (request,) = seen
    assert request.method == "POST"
    assert str(request.url) == f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE_ID}"
    assert request.headers["xi-api-key"] == "k"
    assert request.headers["accept"] == "audio/mpeg"
    assert json.loads(request.content) == {"text": "hello", "model_id": MODEL_ID}


def test_narrate_error_writes_nothing(tmp_path, monkeypatch):
    monkeypatch.setenv("ELEVENLABS_API_KEY", "k")
    mock_client(monkeypatch, 401, [])
    out = tmp_path / "voice.mp3"
    with pytest.raises(httpx.HTTPStatusError):
        narrate("hello", out)
    assert not out.exists()


def test_narrate_needs_key(tmp_path, monkeypatch):
    monkeypatch.delenv("ELEVENLABS_API_KEY", raising=False)
    seen = []
    mock_client(monkeypatch, 200, seen)
    with pytest.raises(RuntimeError):
        narrate("hello", tmp_path / "voice.mp3")
    assert seen == []


def test_mux(monkeypatch):
    calls = []

    def run(argv, check):
        calls.append((argv, check))
        return subprocess.CompletedProcess(argv, 0)

    monkeypatch.setattr(mux_module.subprocess, "run", run)
    out = mux(Path("v.mp4"), Path("a.mp3"), Path("o.mp4"))
    assert out == Path("o.mp4")
    (argv, check), = calls
    assert check is True
    assert argv[0] == "ffmpeg"
    assert argv[argv.index("-i") + 1] == "v.mp4"
    assert argv[-1] == "o.mp4"
    joined = " ".join(argv)
    for part in ("-i a.mp3", "-map 0:v:0 -map 1:a:0", "-c:v copy", "-c:a aac", "-shortest"):
        assert part in joined


def test_mux_failure(monkeypatch):
    def run(argv, check):
        done = subprocess.CompletedProcess(argv, 1)
        if check:
            done.check_returncode()
        return done

    monkeypatch.setattr(mux_module.subprocess, "run", run)
    with pytest.raises(subprocess.CalledProcessError):
        mux(Path("v.mp4"), Path("a.mp3"), Path("o.mp4"))
