import shutil
import subprocess
from pathlib import Path

import pytest

from pointbreak.ablation import sandbox


def test_command_is_locked_down(monkeypatch):
    seen = {}

    def run(cmd, **kwargs):
        work = Path(cmd[cmd.index("-v") + 1].removesuffix(":/work:ro"))
        seen.update(cmd=cmd, kwargs=kwargs, work=work, mode=work.stat().st_mode & 0o777)
        seen["files"] = {p.name: p.read_text() for p in work.iterdir()}
        return subprocess.CompletedProcess(cmd, 0, "ANSWER: NONE\n", "")

    monkeypatch.setattr(sandbox.subprocess, "run", run)
    assert sandbox.run_code("print(1)", {"a": 1}) == "ANSWER: NONE\n"
    cmd = " ".join(seen["cmd"])
    assert cmd.startswith("docker run --rm --network none --memory 512m --memory-swap 512m")
    assert "--pids-limit 64 --name " in cmd
    assert cmd.endswith(":/work:ro pointbreak-sandbox:v1 python /work/solve.py")
    assert seen["kwargs"] == {"capture_output": True, "text": True, "timeout": 10}
    assert seen["files"] == {"solve.py": "print(1)", "scene.json": '{"a": 1}'}
    assert seen["mode"] == 0o755
    assert not seen["work"].exists()
    assert not seen["work"].is_relative_to(Path(__file__).resolve().parents[1])


def test_timeout_kills_the_container(monkeypatch):
    calls = []

    def run(cmd, **kwargs):
        calls.append(cmd)
        if cmd[1] == "run":
            raise subprocess.TimeoutExpired(cmd, kwargs["timeout"])
        return subprocess.CompletedProcess(cmd, 1, "", "no such container")

    monkeypatch.setattr(sandbox.subprocess, "run", run)
    assert sandbox.run_code("while True: pass", {}, timeout_s=3) == ""
    assert calls[1] == ["docker", "kill", calls[0][calls[0].index("--name") + 1]]


def test_crashed_code_returns_its_stdout(monkeypatch):
    done = subprocess.CompletedProcess([], 1, "partial", "Traceback")
    monkeypatch.setattr(sandbox.subprocess, "run", lambda cmd, **kw: done)
    assert sandbox.run_code("x", {}) == "partial"


def test_docker_failure_raises_instead_of_looking_like_output(monkeypatch):
    done = subprocess.CompletedProcess([], 125, "", "Unable to find image")
    monkeypatch.setattr(sandbox.subprocess, "run", lambda cmd, **kw: done)
    with pytest.raises(RuntimeError, match="Unable to find image"):
        sandbox.run_code("x", {})


def _image_ready() -> bool:
    if shutil.which("docker") is None:
        return False
    probe = ["docker", "image", "inspect", sandbox.TAG]
    return subprocess.run(probe, capture_output=True).returncode == 0


@pytest.mark.skipif(not _image_ready(), reason="docker or sandbox image unavailable")
def test_real_container():
    assert sandbox.run_code("print('ANSWER: NONE')", {}).strip() == "ANSWER: NONE"
