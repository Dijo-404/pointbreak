from __future__ import annotations

from typing import TYPE_CHECKING

from .base import TaskFamily

if TYPE_CHECKING:
    from ..config import Config


def load_family(cfg: Config) -> TaskFamily:
    if cfg.family == "pipenet":
        from .pipenet import PipeNet

        return PipeNet(cfg.params)
    raise KeyError(cfg.family)
