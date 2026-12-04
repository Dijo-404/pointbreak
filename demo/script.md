Every vision model has a breaking point. Show it a plumbing drawing, ask which fixtures get water, and it does well until the drawing gets busy. Pointbreak measures where.

Here is a task: a water source, pipes, valves, and labelled fixtures. Filled bowties are closed valves. Some pipes cross without joining, drawn as small bridges. Which fixtures receive water? Our answer engine computes the truth from the scene, so code checks every answer, not a person.

Pointbreak turns its dials: how many pipes, how often they cross, and how badly the image is degraded, like a phone photo of a printout. It samples that space, fits a logistic curve, and solves for where accuracy drops to a coin flip.

For Haiku, on clean images, that point sits at {{fits.main.haiku.pointbreaks.0.natural}} pipes, with a confidence interval from {{fits.main.haiku.pointbreaks.0.natural_ci95.0}} to {{fits.main.haiku.pointbreaks.0.natural_ci95.1}}. The fit marks this estimate as {{fits.main.haiku.pointbreaks.0.status}}. For Luna it sits at {{fits.main.luna.pointbreaks.0.natural}} pipes, from {{fits.main.luna.pointbreaks.0.natural_ci95.0}} to {{fits.main.luna.pointbreaks.0.natural_ci95.1}}, marked {{fits.main.luna.pointbreaks.0.status}}. Degrade the image, and Luna's point falls to {{fits.main.luna.pointbreaks.1.natural}} pipes.

Here is a frontier task and its counterfactual twin. The drawing is the same except for a single valve, and the right answer changes. A model guessing from the overall picture misses one.

Why do they fail? On the same frontier tasks, Haiku scores {{ablation.vision.haiku.accuracy}} when it sees the image. Give it the scene as text instead, and it scores {{ablation.text.haiku.accuracy}}. Luna goes from {{ablation.vision.luna.accuracy}} to {{ablation.text.luna.accuracy}}. When Codex writes graph code over the same text, it reaches {{ablation.code.codex.accuracy}}. If the text and code arms beat the vision arm, the problem is reading the drawing, not reasoning about it.

Attribution checks each wrong answer against what-if answers. For Haiku, {{attribution.haiku.crossing_as_joint.count}} wrong answers match the answer you get by treating a pipe crossing as a joint.

Real users do not talk like benchmarks. We crawled real plumbing questions, learned how people phrase them, and asked every frontier task both ways. Haiku scores {{phrasing.haiku.formal}} on the formal question and {{phrasing.haiku.casual}} on the casual one, a gap of {{phrasing.haiku.gap}} percentage points, with a confidence interval from {{phrasing.haiku.ci95.0}} to {{phrasing.haiku.ci95.1}}. For Luna the gap is {{phrasing.luna.gap}} points.

The search emits a benchmark of easy, frontier and beyond tasks, each with a stored scene and an answer the code recomputes. Every number in this video is read from the report files the README links to, and make all replays them without a paid call.

Pointbreak. Find where the model breaks, then prove it.
