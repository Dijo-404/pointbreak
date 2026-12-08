import re

ANSWER_RE = re.compile(r"ANSWER:\s*(NONE|[FLV]\d+(?:\s*,\s*[FLV]\d+)*)\s*$", re.I | re.M)


def parse(text: str) -> list[str] | None:
    found = ANSWER_RE.findall(text)
    if not found:
        return None
    last = found[-1].upper()
    return [] if last == "NONE" else sorted({s.strip() for s in last.split(",")})


def score(parsed: list[str] | None, answer: list[str]) -> tuple[bool, float]:
    if parsed is None:
        return False, 0.0
    got, want = set(parsed), set(answer)
    union = got | want
    return got == want, (len(got & want) / len(union) if union else 1.0)
