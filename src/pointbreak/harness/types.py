from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from ..families.base import Task


class Mode(StrEnum):
    record = "record"
    replay = "replay"
    live = "live"


class CacheMiss(RuntimeError):
    pass


class BudgetExceeded(RuntimeError):
    pass


@dataclass(frozen=True)
class Completion:
    text: str
    usage: dict


@dataclass(frozen=True)
class Response:
    text: str
    usage: dict
    cached: bool
    key: str


@dataclass(frozen=True)
class Result:
    task_id: str
    model: str
    correct: bool
    parsed: list[str] | None
    parse_fail: bool
    jaccard: float
    response: str
    cached: bool


class Backend(Protocol):
    name: str

    async def complete(
        self, model: str, system: str, question: str, image_png: bytes, settings: dict
    ) -> Completion: ...


class Cache(Protocol):
    def get(self, key: str) -> Response | None: ...

    def put(self, key: str, model: str, task_id: str, response: str, usage: dict) -> None: ...


Evaluator = Callable[[list[Task]], list[Result]]
