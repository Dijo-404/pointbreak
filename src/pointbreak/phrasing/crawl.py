import datetime
import hashlib
import json
import os
import re
import time
from pathlib import Path

import httpx

from ..config import Config

SCRAPE = "https://api.firecrawl.dev/v1/scrape"
LISTING = "https://diy.stackexchange.com/questions?tab=newest&page={}"
SITE = "https://diy.stackexchange.com"
PLUMBING_TAGS = frozenset(
    {
        "plumbing",
        "pipes",
        "drainage",
        "drain",
        "faucet",
        "water-supply",
        "valves",
        "toilet",
        "water-heater",
        "sink",
        "sewer",
        "pex",
        "shower",
        "water-pressure",
    }
)
MAX_PAGES = 200

_SUMMARY = re.compile(r'id="question-summary-')
_LINK = re.compile(r'href="(?:https://diy\.stackexchange\.com)?(/questions/\d+/[^"#?]+)"')
_TAG = re.compile(r'href="(?:https://diy\.stackexchange\.com)?/questions/tagged/([^"#?/]+)"')
_sleep = time.sleep


def _make_client() -> httpx.Client:
    return httpx.Client(timeout=60)


def _scrape(client: httpx.Client, key: str, url: str, fmt: str, retries: int) -> str:
    for attempt in range(retries + 1):
        r = client.post(
            SCRAPE,
            headers={"Authorization": f"Bearer {key}"},
            json={"url": url, "formats": [fmt]},
        )
        transient = r.status_code == 429 or r.status_code >= 500
        if not transient or attempt == retries:
            break
        _sleep(2**attempt)
    r.raise_for_status()
    return r.json()["data"][fmt]


def _questions(html: str) -> list[tuple[str, set[str]]]:
    found = []
    for block in _SUMMARY.split(html)[1:]:
        if link := _LINK.search(block):
            found.append((SITE + link.group(1), set(_TAG.findall(block))))
    return found


def crawl(cfg: Config, out: Path = Path("phrasing")) -> int:
    raw = out / "raw"
    if raw.is_dir() and any(raw.glob("*.json")):
        return len((out / "sources.jsonl").read_text(encoding="utf-8").splitlines())
    key = os.environ.get("FIRECRAWL_API_KEY")
    if not key:
        raise RuntimeError("FIRECRAWL_API_KEY is not set")
    p, retries = cfg.phrasing, cfg.harness.max_retries
    urls: list[str] = []
    with _make_client() as client:
        for page in range(1, MAX_PAGES + 1):
            listed = _questions(_scrape(client, key, LISTING.format(page), "rawHtml", retries))
            for url, tags in listed:
                if tags & PLUMBING_TAGS and url not in urls and len(urls) < p.max_questions:
                    urls.append(url)
            if not listed or len(urls) >= p.max_questions:
                break
        if len(urls) < p.min_questions:
            raise RuntimeError(f"found {len(urls)} plumbing questions, need {p.min_questions}")
        texts = [_scrape(client, key, url, "markdown", retries) for url in urls]
    date = datetime.date.today().isoformat()
    raw.mkdir(parents=True, exist_ok=True)
    for url, text in zip(urls, texts):
        name = hashlib.sha256(url.encode()).hexdigest()[:16]
        page = {"url": url, "crawl_date": date, "text": text}
        (raw / f"{name}.json").write_text(
            json.dumps(page, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
    lines = [json.dumps({"url": u, "crawl_date": date}, sort_keys=True) for u in sorted(urls)]
    (out / "sources.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(urls)
