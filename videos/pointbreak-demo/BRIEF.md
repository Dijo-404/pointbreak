---
workflow: product-launch-video
flow: automation
storyboard: no
message: "Find the exact point where a vision model breaks, then prove it"
destination: youtube
aspect: "16:9"
language: en
length: "120-150s"
angle: show-and-sell
---
## Intent
Product demo of Pointbreak (repo + https://pointbreak-five.vercel.app/): premium launch-video look, real UI recordings, never invented features.
Length is 2-2.5 min (user chose it over the pasted 60-90s; docs/submission.md needs 2-3 min).

## Assets
- Live site capture in capture/, real benchmark task images in ../../benchmark/v1
- Signed-in scenes (runs, task review, report) from a user-supplied demo account. Credentials in ~/.pb-demo.env. View only: no new runs, no spend.

## Customizations
- Voice: local Kokoro. Music: self-synthesized ambient bed. Captions synced.
- Narration based on ../../demo/script.md, numbers from web/src/data/results.json.

## Notes
- No overclaiming: intervals overlap; no crossing/degradation effect shown; hand check not done; drop the ablation conditional and the Haiku crossing-as-joint line.
- Closing card shows the Vercel URL only (repo is private).
- Build frames inline, no subagents. Do not commit videos/.
- 1920x1080, record the site zoomed (content is max-w-6xl).
