from pathlib import Path

import yaml
from pydantic import BaseModel

from .families.base import ParamSpec


class ModelCfg(BaseModel):
    id: str
    provider: str
    role: str = "vision"


class Settings(BaseModel):
    temperature: float
    max_tokens: int
    image_long_side: int


class SearchCfg(BaseModel):
    round0_points: int
    rounds: int
    points_per_round: int
    holdout_points: int
    candidates: int
    min_dist: float
    bootstrap: int
    acquisition_bootstrap: int
    lambda_: float
    stop_ci_width: float
    stop_crossing: float


class BudgetCfg(BaseModel):
    max_calls: int
    max_usd: float


class HarnessCfg(BaseModel):
    concurrency: int
    max_retries: int


class PilotCfg(BaseModel):
    tasks_per_corner: int
    easy_min: float
    hard_max: float


class ValidatorsCfg(BaseModel):
    reach_min: float
    reach_max: float
    blind_tasks: int
    blind_max: float
    rebuild_tasks: int
    hand_check_tasks: int


class EmitCfg(BaseModel):
    reference: str
    easy_min: float
    frontier_low: float
    frontier_high: float
    beyond_max: float
    per_tier: int
    version: str
    readme_tasks: dict[str, int]


class AblationCfg(BaseModel):
    tasks: int
    code_model: str
    sandbox_timeout_s: int
    sandbox_memory_mb: int


class PhrasingCfg(BaseModel):
    tasks: int
    min_questions: int
    max_questions: int
    templates: int
    names: int


class Config(BaseModel):
    global_seed: int
    family: str
    prompt_version: str
    models: dict[str, ModelCfg]
    settings: Settings
    params: dict[str, ParamSpec]
    search: SearchCfg
    budget: BudgetCfg
    harness: HarnessCfg
    pilot: PilotCfg
    validators: ValidatorsCfg
    emit: EmitCfg
    ablation: AblationCfg
    phrasing: PhrasingCfg

    def vision_models(self) -> list[str]:
        return [alias for alias, m in self.models.items() if m.role == "vision"]

    # pipenet keeps the original paths; other families get their own, so runs never mix
    def run_name(self, run: str | None = None) -> str:
        if run:
            return run
        return "main" if self.family == "pipenet" else self.family

    def benchmark_dir(self) -> Path:
        prefix = "" if self.family == "pipenet" else f"{self.family}-"
        return Path("benchmark") / f"{prefix}{self.emit.version}"

    def pilot_report(self) -> Path:
        name = "pilot.json" if self.family == "pipenet" else f"pilot.{self.family}.json"
        return Path("reports") / name


def load_config(path: Path | str = "config.yaml") -> Config:
    raw = yaml.safe_load(Path(path).read_text())
    raw["search"]["lambda_"] = raw["search"].pop("lambda")
    return Config.model_validate(raw)
