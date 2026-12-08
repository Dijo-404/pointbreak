"""Synthesize an original ambient bed, duck it under the voice, and write assets/music.wav + assets/mix.wav."""
import json, subprocess
import numpy as np, soundfile as sf

SR = 48000
tl = json.load(open("assets/timeline.json"))
N = int(tl["duration"] * SR)
rng = np.random.default_rng(7)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
BEAT = 60 / 90
BAR2 = 8 * BEAT
CHORDS = [[45, 57, 60, 64, 71], [41, 57, 60, 64, 69], [48, 55, 59, 64, 67], [43, 55, 59, 62, 64]]
music = np.zeros((N, 2))

def add(start, sig, pan=0.0, gain=1.0):
    i = int(start * SR)
    if i >= N: return
    sig = sig[: N - i] * gain
    music[i : i + len(sig), 0] += sig * (1 - max(pan, 0))
    music[i : i + len(sig), 1] += sig * (1 + min(pan, 0))

def tone(f, dur, attack, release, harmonics=(1, 0.25, 0.08)):
    t = np.arange(int(dur * SR)) / SR
    env = np.minimum(1, t / attack) * np.minimum(1, (dur - t) / release)
    return env * sum(a * np.sin(2 * np.pi * f * (k + 1) * t) for k, a in enumerate(harmonics))

solution = tl["scenes"][2]["start"]
close = tl["scenes"][-1]["start"]
for n in range(int(tl["duration"] / BAR2) + 1):
    t0, ch = n * BAR2, CHORDS[n % 4]
    add(t0, tone(hz(ch[0] - 12), BAR2 + 0.6, 0.5, 1.2, (1, 0.15)), gain=0.20)
    for j, m in enumerate(ch[1:]):
        for det, pan in ((-0.07, -0.5), (0.07, 0.5)):
            add(t0, tone(hz(m + det), BAR2 + 1.4, 1.6, 1.8), pan, 0.045)
    if solution - BAR2 < t0 < close:
        arp = [ch[1] + 12, ch[3] + 12, ch[2] + 12, ch[4] + 12]
        for k in range(16):
            at = t0 + k * BEAT / 2
            if at < solution or at >= close: continue
            t = np.arange(int(0.5 * SR)) / SR
            pluck = np.sin(2 * np.pi * hz(arp[k % 4]) * t) * np.exp(-t * 11) * np.minimum(1, t / 0.004)
            add(at, pluck, 0.35 if k % 2 else -0.35, 0.07)
            add(at + BEAT * 0.75, pluck, -0.5 if k % 2 else 0.5, 0.025)
            if k % 2 == 0:
                t = np.arange(int(0.35 * SR)) / SR
                kick = np.sin(2 * np.pi * (45 * t + 35 * (1 - np.exp(-t * 30)) / 30)) * np.exp(-t * 14)
                add(at, kick, 0, 0.16 if k % 4 == 0 else 0.07)

for s in tl["scenes"][1:]:
    d = 0.9
    t = np.arange(int(d * SR)) / SR
    noise = np.convolve(rng.standard_normal(len(t)), np.ones(24) / 24, "same")
    add(s["start"] - 0.55, noise * np.sin(np.pi * t / d) ** 3, 0, 0.12)
    t = np.arange(int(1.6 * SR)) / SR
    add(s["start"], np.sin(2 * np.pi * 55 * t) * np.exp(-t * 3) * np.minimum(1, t / 0.01), 0, 0.18)

music /= np.abs(music).max()
t = np.arange(N) / SR
music *= (np.minimum(1, t / 2.0) * np.minimum(1, (tl["duration"] - t) / 3.5))[:, None]
sf.write("assets/music.wav", music * 0.8, SR)

subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "assets/voice.wav", "-ar", str(SR), "assets/voice48.wav"], check=True)
voice, _ = sf.read("assets/voice48.wav")
voice = np.pad(voice, (0, max(0, N - len(voice))))[:N]
duck = np.ones(N)
for s in tl["scenes"]:
    for line in s["lines"]:
        duck[int((line["start"] - 0.15) * SR) : int((line["end"] + 0.25) * SR)] = 0.42
win = int(0.35 * SR)
c = np.cumsum(np.pad(duck, (win // 2, win - win // 2), mode="edge"))
duck = (c[win:] - c[:-win]) / win
voice *= 0.7 / np.abs(voice).max()
mix = music * 0.22 * duck[:, None] + voice[:, None]
sf.write("assets/mix_raw.wav", mix, SR)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "assets/mix_raw.wav", "-af",
                "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", str(SR), "assets/mix.wav"], check=True)
