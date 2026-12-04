import subprocess
from pathlib import Path


def mux(video: Path, audio: Path, out: Path) -> Path:
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(video),
            "-i", str(audio),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-c:a", "aac",
            "-shortest",
            str(out),
        ],
        check=True,
    )
    return out
