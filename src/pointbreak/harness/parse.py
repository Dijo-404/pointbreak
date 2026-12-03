def parse(text: str) -> list[str] | None:
    raise NotImplementedError


def score(parsed: list[str] | None, answer: list[str]) -> tuple[bool, float]:
    raise NotImplementedError
