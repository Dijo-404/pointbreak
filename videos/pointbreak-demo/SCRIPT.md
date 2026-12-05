# Narration script

Voice: Kokoro `af_heart`, local. Total 02:35.6. Captions in the video use these timings (open and close are shown as titles).

## 1. Cinematic opening (00:00.0 to 00:04.7)

- `00:01.6-00:03.8` Every vision model has a breaking point.

## 2. The problem (00:04.7 to 00:17.2)

- `00:05.4-00:10.6` Most visual benchmarks set difficulty by hand, then report a single accuracy number.
- `00:10.9-00:13.1` That number depends on dials someone picked.
- `00:13.4-00:16.3` It never tells you where a model actually stops working.

## 3. The product (00:17.2 to 00:29.7)

- `00:17.9-00:20.0` Pointbreak searches for that point instead.
- `00:20.3-00:24.5` It draws pipe networks, asks vision models which fixtures receive water,
- `00:24.8-00:28.8` and raises the difficulty until accuracy falls to fifty percent.

## 4. One real task (00:29.7 to 00:42.4)

- `00:30.4-00:33.2` Here is one task. Water enters at the source.
- `00:33.5-00:35.7` Filled valves are closed, and they block it.
- `00:36.0-00:39.1` The correct answer is computed from the graph, in code.
- `00:39.4-00:41.5` No model ever writes the answer key.

## 5. Searching for the pointbreak (00:42.4 to 01:04.6)

- `00:43.1-00:47.7` Three dials set the difficulty: pipe count, crossings, and image damage.
- `00:48.0-00:50.6` A logistic fit chooses where to sample next.
- `00:50.8-00:58.1` With full image damage, Claude Haiku's fitted pointbreak is about fifty pipes. GPT Luna's is about thirty nine.
- `00:58.4-01:03.7` The intervals overlap, so we claim no ranking. Pipe count is the dial with a clear effect.

## 6. Benchmark explorer (01:04.6 to 01:17.0)

- `01:05.3-01:10.8` The search produces a benchmark of sixty tasks, from Easy, through Frontier, to Beyond.
- `01:11.0-01:16.1` Filter them, open any one, and see its image, its dials, and its predicted accuracy.

## 7. Counterfactual twin (01:17.0 to 01:32.2)

- `01:17.7-01:20.2` Frontier tasks get a counterfactual twin.
- `01:20.5-01:24.0` Open a single valve, V one, and the true answer changes.
- `01:24.3-01:29.2` On this pair, Luna's recorded reply named just one fixture on the original,
- `01:29.4-01:31.3` then got the twin exactly right.

## 8. Run your model (local replay) (01:32.2 to 01:51.9)

- `01:32.9-01:37.8` In the web app, you can run your own model, with your own OpenRouter key, under a spend cap.
- `01:38.1-01:41.8` What you see here is a local replay of recorded Luna answers.
- `01:42.1-01:45.5` Accuracy with its interval, and consistency across twins.
- `01:45.7-01:51.0` Every reply is open to review, and the report exports as Markdown or HTML.

## 9. Checkable evidence (01:51.9 to 02:11.1)

- `01:52.6-01:57.3` The evidence is checkable. An independent solver agrees on all eighty answers.
- `01:57.5-02:02.8` Twenty scenes rebuild byte for byte. Eight deliberately broken solvers are all caught.
- `02:03.1-02:04.7` A blank image scores zero.
- `02:05.0-02:10.2` And Codex, writing code over the scene as text, solves all thirty ablation tasks.

## 10. Under the hood (02:11.1 to 02:27.2)

- `02:11.8-02:17.6` Under the hood, a Python pipeline: generator, harness, frontier search, benchmark, and validators.
- `02:17.8-02:22.4` A response cache replays every model call in Docker, with no API key.
- `02:22.7-02:26.3` The web app runs on Next.js, Supabase, and Vercel.

## 11. Closing (02:27.2 to 02:35.6)

- `02:27.9-02:28.8` Pointbreak.
- `02:29.1-02:31.7` Find where the model breaks, then check the proof.
