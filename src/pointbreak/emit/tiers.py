import numpy as np

from ..config import Config
from ..families.base import TaskFamily
from .types import Entry


def classify(p_hat: float, cfg: Config) -> str | None:
    raise NotImplementedError


def select(cfg: Config, family: TaskFamily, coefs: dict[str, np.ndarray]) -> list[Entry]:
    raise NotImplementedError
