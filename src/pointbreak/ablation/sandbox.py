import json
import subprocess
import tempfile
import uuid
from pathlib import Path

TAG = "pointbreak-sandbox:v1"
DOCKER_FAILED = 125


def run_code(code: str, scene: dict, timeout_s: int = 10, memory_mb: int = 512) -> str:
    name = f"pointbreak-{uuid.uuid4().hex}"
    with tempfile.TemporaryDirectory() as work:
        (Path(work) / "solve.py").write_text(code)
        (Path(work) / "scene.json").write_text(json.dumps(scene))
        # The container user is not the host user, so it needs read access.
        for path in (Path(work), *Path(work).iterdir()):
            path.chmod(0o755)
        cmd = [
            "docker", "run", "--rm",
            "--network", "none",
            "--memory", f"{memory_mb}m",
            "--memory-swap", f"{memory_mb}m",
            "--pids-limit", "64",
            "--name", name,
            "-v", f"{work}:/work:ro",
            TAG, "python", "/work/solve.py",
        ]  # fmt: skip
        try:
            done = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_s)
        except subprocess.TimeoutExpired:
            subprocess.run(["docker", "kill", name], capture_output=True)
            return ""
    # Docker's own failure must not be cached as the output of the code.
    if done.returncode == DOCKER_FAILED:
        raise RuntimeError(f"docker run failed: {done.stderr.strip()}")
    return done.stdout
