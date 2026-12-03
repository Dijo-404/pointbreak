from ..config import Config
from .types import Backend, Cache, Mode, Response


class Client:
    def __init__(self, cfg: Config, backend: Backend, cache: Cache, mode: Mode):
        raise NotImplementedError

    async def ask(
        self, alias: str, task_id: str, image_png: bytes, question: str, system: str
    ) -> Response:
        raise NotImplementedError
