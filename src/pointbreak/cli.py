import json
from pathlib import Path
from typing import Annotated

import typer

from .config import Config, load_config
from .harness.types import Mode

app = typer.Typer(no_args_is_help=True, add_completion=False)

ConfigOpt = Annotated[Path, typer.Option("--config", help="Path to config.yaml.")]
ModeOpt = Annotated[Mode, typer.Option("--mode", envvar="POINTBREAK_MODE")]
RunDefault = Annotated[
    str | None, typer.Option("--run", help="Run id under runs/. Default: the config family's.")
]


def _cfg(path: Path) -> Config:
    return load_config(path)


@app.command()
def sample(
    x: Annotated[list[float], typer.Option("--x", help="One value per dial in [0, 1].")],
    n: int = 3,
    family: str = "pipenet",
    out: Path = Path("samples"),
    config: ConfigOpt = Path("config.yaml"),
) -> None:
    from .build import build_task
    from .families import load_family
    from .io import save_task

    cfg = _cfg(config)
    fam = load_family(cfg)
    for index in range(n):
        task = build_task(fam, tuple(x), index, cfg.global_seed)
        save_task(task, out / task.task_id)
        typer.echo(out / task.task_id)


@app.command()
def smoke(
    model: Annotated[list[str], typer.Option("--model")],
    mode: ModeOpt = Mode.live,
    config: ConfigOpt = Path("config.yaml"),
) -> None:
    from .harness.smoke import run_smoke

    typer.echo(run_smoke(_cfg(config), model, mode))


@app.command()
def pilot(
    model: str,
    mode: ModeOpt = Mode.replay,
    config: ConfigOpt = Path("config.yaml"),
    out: Annotated[Path | None, typer.Option("--out", help="Pilot report to update.")] = None,
) -> None:
    from .harness.evaluate import make_evaluator
    from .search.pilot import run_pilot

    cfg = _cfg(config)
    typer.echo(run_pilot(cfg, model, make_evaluator(cfg, model, mode), out or cfg.pilot_report()))


@app.command()
def search(
    model: str,
    run: RunDefault = None,
    mode: ModeOpt = Mode.replay,
    config: ConfigOpt = Path("config.yaml"),
) -> None:
    from .harness.evaluate import make_evaluator
    from .search.loop import run_search

    cfg = _cfg(config)
    typer.echo(run_search(cfg, model, cfg.run_name(run), make_evaluator(cfg, model, mode)))


@app.command()
def fit(run: RunDefault = None, config: ConfigOpt = Path("config.yaml")) -> None:
    from .search.fit import fit_dir

    cfg = _cfg(config)
    fit_dir(cfg, cfg.run_name(run))


@app.command()
def emit(
    run: RunDefault = None,
    reference: str | None = None,
    rl: bool = False,
    config: ConfigOpt = Path("config.yaml"),
) -> None:
    from .emit.run import run_emit

    cfg = _cfg(config)
    out = run_emit(cfg, cfg.run_name(run), reference or cfg.emit.reference, cfg.benchmark_dir())
    typer.echo(out)
    if rl:
        from .emit.rl import write_rl_export

        typer.echo(write_rl_export(out, out / "rl_export.jsonl"))


@app.command()
def validate(
    run: RunDefault = None,
    mode: ModeOpt = Mode.replay,
    config: ConfigOpt = Path("config.yaml"),
) -> None:
    from .checks.run import run_all

    cfg = _cfg(config)
    summary = run_all(cfg, cfg.run_name(run), mode)
    typer.echo(summary)
    if not summary["ok"]:
        raise typer.Exit(1)


@app.command()
def report(run: RunDefault = None, config: ConfigOpt = Path("config.yaml")) -> None:
    from .report.run import run_report

    cfg = _cfg(config)
    run_report(cfg, cfg.run_name(run))


@app.command("rebuild-check")
def rebuild_check(n: int = 20, config: ConfigOpt = Path("config.yaml")) -> None:
    from .checks.rebuild import rebuild_check as check

    result = check(_cfg(config), n)
    typer.echo(result)
    if not result["ok"]:
        raise typer.Exit(1)


@app.command()
def attribute(run: RunDefault = None, config: ConfigOpt = Path("config.yaml")) -> None:
    from .attribution.run import run_attribution

    cfg = _cfg(config)
    typer.echo(run_attribution(cfg, cfg.run_name(run)))


@app.command()
def mutation(config: ConfigOpt = Path("config.yaml")) -> None:
    from .checks.mutation import run_mutation

    result = run_mutation(_cfg(config))
    typer.echo(result)
    if not result["ok"]:
        raise typer.Exit(1)


@app.command()
def metrics(run: RunDefault = None, config: ConfigOpt = Path("config.yaml")) -> None:
    from .checks.metrics import run_metrics

    cfg = _cfg(config)
    typer.echo(run_metrics(cfg, cfg.run_name(run)))


@app.command()
def laya(
    run: RunDefault = None,
    mode: ModeOpt = Mode.replay,
    config: ConfigOpt = Path("config.yaml"),
) -> None:
    from .attribution.laya import run_laya

    cfg = _cfg(config)
    typer.echo(run_laya(cfg, cfg.run_name(run), mode))


@app.command()
def summarize(
    run: RunDefault = None,
    mode: ModeOpt = Mode.replay,
    config: ConfigOpt = Path("config.yaml"),
) -> None:
    from .attribution.summarize import run_summaries

    cfg = _cfg(config)
    typer.echo(run_summaries(cfg, cfg.run_name(run), mode))


@app.command()
def handcheck(
    benchmark: Path = Path("benchmark/v1"),
    n: int | None = None,
    seed: int = 0,
    out: Path = Path("reports/hand_check.md"),
    key: Path = Path("reports/hand_check_key.json"),
    config: ConfigOpt = Path("config.yaml"),
) -> None:
    from .checks.handcheck import handcheck_key, handcheck_sheet

    count = n or _cfg(config).validators.hand_check_tasks
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(handcheck_sheet(benchmark, count, seed))
    key.write_text(json.dumps(handcheck_key(benchmark, count, seed), indent=2, sort_keys=True))
    typer.echo(out)


@app.command("handcheck-score")
def handcheck_score(
    sheet: Path = Path("reports/hand_check.md"),
    key: Path = Path("reports/hand_check_key.json"),
) -> None:
    from .checks.handcheck import score

    typer.echo(json.dumps(score(sheet.read_text(), json.loads(key.read_text())), indent=2))


@app.command()
def ablation(
    run: RunDefault = None,
    mode: ModeOpt = Mode.replay,
    config: ConfigOpt = Path("config.yaml"),
) -> None:
    from .ablation.run import run_ablation

    cfg = _cfg(config)
    typer.echo(run_ablation(cfg, cfg.run_name(run), mode))


@app.command()
def phrasing(
    step: Annotated[str, typer.Argument(help="crawl | extract | run")],
    run: RunDefault = None,
    mode: ModeOpt = Mode.replay,
    config: ConfigOpt = Path("config.yaml"),
) -> None:
    cfg = _cfg(config)
    if step == "crawl":
        from .phrasing.crawl import crawl

        typer.echo(crawl(cfg))
    elif step == "extract":
        from .phrasing.extract import extract_patterns

        typer.echo(extract_patterns(cfg, mode))
    elif step == "run":
        from .phrasing.run import run_phrasing

        typer.echo(run_phrasing(cfg, cfg.run_name(run), mode))
    else:
        raise typer.BadParameter(step)


@app.command()
def demo(
    video: Path,
    template: Path = Path("demo/script.md"),
    out: Path = Path("demo/out/final.mp4"),
) -> None:
    from .demo.mux import mux
    from .demo.narrate import narrate
    from .demo.script import render_script

    audio = narrate(render_script(template), out.with_suffix(".mp3"))
    typer.echo(mux(video, audio, out))


@app.command()
def interaction(run: RunDefault = None, config: ConfigOpt = Path("config.yaml")) -> None:
    from .search.interact import run as run_interaction

    cfg = _cfg(config)
    typer.echo(run_interaction(cfg, cfg.run_name(run)))


@app.command()
def irt(run: RunDefault = None, config: ConfigOpt = Path("config.yaml")) -> None:
    from .search.irt import run as run_irt

    cfg = _cfg(config)
    typer.echo(run_irt(cfg, cfg.run_name(run)))


if __name__ == "__main__":
    app()
