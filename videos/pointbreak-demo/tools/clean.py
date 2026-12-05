"""webm -> mp4, holding the last good frame over recorder frames that arrive as a 2x2 tile."""
import subprocess, sys, glob, os
import numpy as np

W, H = 2880, 1620
os.makedirs("assets/video", exist_ok=True)
for src in sys.argv[1:] or sorted(glob.glob("clips/*.webm")):
    out = f"assets/video/{os.path.basename(src)[:-5]}.mp4"
    dec = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", src, "-vf", f"fps=30,scale={W}:{H}",
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{W}x{H}", "-r", "30", "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
                            "-crf", "16", "-g", "30", "-pix_fmt", "yuv420p", "-threads", "6", out], stdin=subprocess.PIPE)
    n = fixed = pending = 0
    good = None
    while len(buf := dec.stdout.read(W * H * 3)) == W * H * 3:
        f = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        q = f[: H // 2 : 3, : W // 2 : 3].astype(np.int16)
        others = (f[: H // 2 : 3, W // 2 :: 3], f[H // 2 :: 3, : W // 2 : 3], f[H // 2 :: 3, W // 2 :: 3])
        n += 1
        if q.std() > 1 and all(np.abs(q - o).mean() < 3 for o in others):
            fixed += 1
            if good is None:
                pending += 1
                continue
        else:
            good = buf
        for _ in range(pending + 1):
            enc.stdin.write(good)
        pending = 0
    enc.stdin.close()
    if dec.wait() or enc.wait():
        sys.exit(f"ffmpeg failed on {src}")
    print(os.path.basename(out), n, "frames,", fixed, "repaired")
