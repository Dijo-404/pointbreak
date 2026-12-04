import json
import subprocess
import tempfile
import uuid
from pathlib import Path

TAG = "pointbreak-sandbox:v1"
# Docker's own exit codes; the wrapper keeps the container's status at 0 or 1.
DOCKER_FAILED = (125, 126, 127)
WRAPPER = (
    "import subprocess, sys; "
    "sys.exit(subprocess.run([sys.executable, sys.argv[1]]).returncode != 0)"
)
CLEANUP_TIMEOUT_S = 10


def _quiet(cmd: list[str]) -> None:
    try:
        subprocess.run(cmd, capture_output=True, timeout=CLEANUP_TIMEOUT_S)
    except (subprocess.TimeoutExpired, OSError):
        pass


def run_code(code: str, scene: dict, timeout_s: int = 10, memory_mb: int = 512) -> str:
    name = f"pointbreak-{uuid.uuid4().hex}"
    with tempfile.TemporaryDirectory() as work:
        (Path(work) / "solve.py").write_text(code)
        (Path(work) / "scene.json").write_text(json.dumps(scene))
        # The container user is not the host user, so it needs read access.
        Path(work).chmod(0o755)
        for path in Path(work).iterdir():
            path.chmod(0o644)
        cmd = [
            "docker", "run", "--rm",
            "--network", "none",
            "--memory", f"{memory_mb}m",
            "--memory-swap", f"{memory_mb}m",
            "--pids-limit", "64",
            "--cpus", "1",
            "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges",
            "--read-only",
            "--tmpfs", "/tmp:size=16m",
            "--name", name,
            "-v", f"{work}:/work:ro",
            TAG, "python", "-c", WRAPPER, "/work/solve.py",
        ]  # fmt: skip
        try:
            done = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_s)
        except subprocess.TimeoutExpired:
            _quiet(["docker", "kill", name])
            _quiet(["docker", "rm", "-f", name])
            return ""
    # Docker's own failure must not be cached as the output of the code.
    if done.returncode in DOCKER_FAILED:
        raise RuntimeError(f"docker run failed: {done.stderr.strip()}")
    return done.stdout
