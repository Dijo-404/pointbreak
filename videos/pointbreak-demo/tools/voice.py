"""Voice each line with Kokoro, concatenate, and write exact caption timings to assets/timeline.json."""
import json, os, sys
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro

models = sys.argv[1]
k = Kokoro(f"{models}/kokoro-v1.0.onnx", f"{models}/voices-v1.0.bin")
scenes = json.load(open("tools/narration.json"))
SR, LEAD, GAP, TAIL = 24000, 0.7, 0.28, 0.9
audio, t, timeline = [], 0.0, []
def silence(s): return np.zeros(int(round(s * SR)), dtype=np.float32)
for i, scene in enumerate(scenes):
    start, parts, lines = t, [silence(LEAD if i else 1.6)], []
    cur = len(parts[0]) / SR
    for n, text in enumerate(scene["lines"]):
        wav, sr = k.create(text.replace("Pointbreak", "Point break"), voice="af_heart", speed=1.02, lang="en-us")
        assert sr == SR
        lines.append({"text": text, "start": round(start + cur, 3), "end": round(start + cur + len(wav) / SR, 3)})
        gap = silence(GAP if n < len(scene["lines"]) - 1 else TAIL)
        parts += [wav.astype(np.float32), gap]
        cur += (len(wav) + len(gap)) / SR
    if scene["id"] == "close":
        parts.append(silence(3.0))
    block = np.concatenate(parts)
    dur = len(block) / SR
    audio.append(block)
    t += dur
    timeline.append({"id": scene["id"], "start": round(start, 3), "duration": round(dur, 3), "lines": lines})
os.makedirs("assets", exist_ok=True)
sf.write("assets/voice.wav", np.concatenate(audio), SR)
json.dump({"duration": round(t, 3), "scenes": timeline}, open("assets/timeline.json", "w"), indent=1)
for s in timeline:
    print(s["id"], s["start"], s["duration"])
print("total", round(t, 2))
