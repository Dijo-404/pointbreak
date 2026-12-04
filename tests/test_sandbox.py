import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from pointbreak.ablation import sandbox


def test_command_is_locked_down(monkeypatch):
    seen = {}

    def run(cmd, **kwargs):
        work = Path(cmd[cmd.index("-v") + 1].removesuffix(":/work:ro"))
        seen.update(cmd=cmd, kwargs=kwargs, work=work, mode=work.stat().st_mode & 0o777)
        seen["files"] = {p.name: p.read_text() for p in work.iterdir()}
        seen["modes"] = {p.name: p.stat().st_mode & 0o777 for p in work.iterdir()}
        return subprocess.CompletedProcess(cmd, 0, "ANSWER: NONE\n", "")

    monkeypatch.setattr(sandbox.subprocess, "run", run)
    assert sandbox.run_code("print(1)", {"a": 1}) == "ANSWER: NONE\n"
    cmd = " ".join(seen["cmd"])
    assert cmd.startswith(
        "docker run --rm --network none --memory 512m --memory-swap 512m --pids-limit 64 "
        "--cpus 1 --cap-drop ALL --security-opt no-new-privileges "
        "--read-only --tmpfs /tmp:size=16m --name "
    )
    assert seen["cmd"][-5:] == [sandbox.TAG, "python", "-c", sandbox.WRAPPER, "/work/solve.py"]
    assert seen["cmd"][-6].endswith(":/work:ro")
    assert seen["kwargs"] == {"capture_output": True, "text": True, "timeout": 10}
    assert seen["files"] == {"solve.py": "print(1)", "scene.json": '{"a": 1}'}
    assert seen["mode"] == 0o755
    assert seen["modes"] == {"solve.py": 0o644, "scene.json": 0o644}
    assert not seen["work"].exists()
    assert not seen["work"].is_relative_to(Path(__file__).resolve().parents[1])


def test_timeout_kills_and_removes_the_container(monkeypatch):
    calls = []

    def run(cmd, **kwargs):
        calls.append((cmd, kwargs))
        if cmd[1] in ("run", "kill"):
            raise subprocess.TimeoutExpired(cmd, kwargs["timeout"])
        return subprocess.CompletedProcess(cmd, 1, "", "no such container")

    monkeypatch.setattr(sandbox.subprocess, "run", run)
    assert sandbox.run_code("while True: pass", {}, timeout_s=3) == ""
    name = calls[0][0][calls[0][0].index("--name") + 1]
    assert [c for c, _ in calls[1:]] == [["docker", "kill", name], ["docker", "rm", "-f", name]]
    assert all(kw["timeout"] == sandbox.CLEANUP_TIMEOUT_S for _, kw in calls[1:])


def test_crashed_code_returns_its_stdout(monkeypatch):
    done = subprocess.CompletedProcess([], 1, "partial", "Traceback")
    monkeypatch.setattr(sandbox.subprocess, "run", lambda cmd, **kw: done)
    assert sandbox.run_code("x", {}) == "partial"


@pytest.mark.parametrize("status", [125, 126, 127])
def test_docker_failure_raises_instead_of_looking_like_output(monkeypatch, status):
    done = subprocess.CompletedProcess([], status, "", "Unable to find image")
    monkeypatch.setattr(sandbox.subprocess, "run", lambda cmd, **kw: done)
    with pytest.raises(RuntimeError, match="Unable to find image"):
        sandbox.run_code("x", {})


@pytest.mark.parametrize(
    "source",
    [
        "import sys\nprint('ANSWER: F1')\nsys.exit({})",
        "import os\nprint('ANSWER: F1', flush=True)\nos._exit({})",
    ],
)
@pytest.mark.parametrize("status", [125, 126, 127])
def test_code_cannot_fake_a_docker_failure(monkeypatch, source, status):
    real = subprocess.run

    def container(cmd, **kwargs):
        work = cmd[cmd.index("-v") + 1].removesuffix(":/work:ro")
        inner = cmd[cmd.index(sandbox.TAG) + 1 :]
        inner = [sys.executable if a == "python" else a.replace("/work", work) for a in inner]
        return real(inner, cwd=work, **kwargs)

    monkeypatch.setattr(sandbox.subprocess, "run", container)
    assert sandbox.run_code(source.format(status), {}) == "ANSWER: F1\n"


def _image_ready() -> bool:
    if shutil.which("docker") is None:
        return False
    probe = ["docker", "image", "inspect", sandbox.TAG]
    try:
        return subprocess.run(probe, capture_output=True, timeout=5).returncode == 0
    except subprocess.TimeoutExpired:
        return False


def test_image_probe_gives_up_on_a_hung_daemon(monkeypatch):
    def run(cmd, **kwargs):
        raise subprocess.TimeoutExpired(cmd, kwargs["timeout"])

    monkeypatch.setattr(shutil, "which", lambda name: "/usr/bin/docker")
    monkeypatch.setattr(subprocess, "run", run)
    assert _image_ready() is False


@pytest.mark.skipif(not _image_ready(), reason="docker or sandbox image unavailable")
@pytest.mark.parametrize(("source", "output"), [
    ("print('ANSWER: NONE')", "ANSWER: NONE"),
    ("import sys; print('ANSWER: F1'); sys.exit(125)", "ANSWER: F1"),
])  # fmt: skip
def test_real_container(source, output):
    assert sandbox.run_code(source, {}).strip() == output
