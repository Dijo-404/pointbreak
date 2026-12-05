# Pointbreak demo video

Output: `renders/video.mp4`. Plan: [STORYBOARD.md](STORYBOARD.md), narration: [SCRIPT.md](SCRIPT.md), brief: [BRIEF.md](BRIEF.md).

## Rebuild

1. `tools/voice.py <dir with kokoro-v1.0.onnx and voices-v1.0.bin>` (needs kokoro-onnx, soundfile, numpy, pillow)
2. `tools/music.py`, `tools/mosaic.py`
3. `tools/record.sh [clip names]` then `tools/clean.py` (the run, review and report clips need the replay server below)
4. `tools/build.py` writes `index.html`; then `npm run check` and `npm run render`

Edit `tools/build.py`, not `index.html`.

## What is real in the video

- Landing, chart, benchmark and results clips: recorded from https://pointbreak-five.vercel.app.
- Run, review and report clips: a local build of `web/` with the Supabase client swapped for a stand-in that serves
  one run rebuilt from the recorded GPT-6 Luna answers in `cache/responses.db` (20 Frontier tasks and 10 twins,
  13 of 20 main tasks correct, 0.633 over all 30, as in `reports/ablation.json`). Labelled on screen as a local replay.
  The scope label was changed to "Replay, 30 tasks". The live app and database were not modified.
- Music and sound effects: synthesized by `tools/music.py`.

## Replay server

Copy `web/` elsewhere, run `tools/replay/export.py` from the repo root into `src/data/demo-rows.json`, replace
`src/lib/supabase/server.ts` with `tools/replay/server.ts`, delete `src/proxy.ts`, set
`typescript.ignoreBuildErrors`, make `scopeLabel` return "Replay, 30 tasks", then `npx next build && npx next start -p 3111`.
