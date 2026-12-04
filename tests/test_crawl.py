import json
from pathlib import Path

import httpx
import pytest

from pointbreak.config import load_config
from pointbreak.phrasing import crawl as crawl_mod
from pointbreak.phrasing.crawl import crawl

CONFIG = Path(__file__).resolve().parents[1] / "config.yaml"
PER_PAGE = 15


def _summary(n: int, tag: str) -> str:
    return (
        f'<div id="question-summary-{n}" data-post-id="{n}">'
        f'<a href="/questions/{n}/question-{n}" class="s-link">Q{n}</a>'
        f'<a href="/questions/tagged/{tag}" class="post-tag">{tag}</a></div>'
    )


def _listing(page: int, pages: int, tag: str) -> str:
    if page > pages:
        return "<html></html>"
    start = (page - 1) * PER_PAGE
    # every third question is off topic; each page repeats the last question of the page before
    first = max(start - 1, 0)
    return "".join(
        _summary(n, "electrical" if n % 3 == 0 else tag) for n in range(first, start + PER_PAGE)
    )


def _patch(monkeypatch, pages=20, tag="plumbing", fail_first=0):
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        assert request.headers["Authorization"] == "Bearer k"
        if len(calls) <= fail_first:
            return httpx.Response(429)
        body = json.loads(request.content)
        url = body["url"]
        if "tab=newest" in url:
            page = int(url.rsplit("=", 1)[1])
            return httpx.Response(200, json={"data": {"rawHtml": _listing(page, pages, tag)}})
        return httpx.Response(200, json={"data": {"markdown": f"text of {url}"}})

    monkeypatch.setattr(
        crawl_mod, "_make_client", lambda: httpx.Client(transport=httpx.MockTransport(handler))
    )
    monkeypatch.setattr(crawl_mod, "_sleep", lambda s: None)
    return calls


@pytest.fixture
def cfg():
    return load_config(CONFIG)


def _lines(out):
    return (out / "sources.jsonl").read_text().splitlines()


def test_caps_at_max_questions(cfg, tmp_path, monkeypatch):
    monkeypatch.setenv("FIRECRAWL_API_KEY", "k")
    _patch(monkeypatch)
    n = crawl(cfg, tmp_path)
    assert n == cfg.phrasing.max_questions
    assert len(list((tmp_path / "raw").glob("*.json"))) == n
    lines = _lines(tmp_path)
    assert len(lines) == n
    urls = [json.loads(line)["url"] for line in lines]
    assert urls == sorted(set(urls))
    page = json.loads(next((tmp_path / "raw").glob("*.json")).read_text())
    assert set(page) == {"url", "crawl_date", "text"}
    assert page["text"] == f"text of {page['url']}"


def test_rerun_makes_no_requests(cfg, tmp_path, monkeypatch):
    monkeypatch.setenv("FIRECRAWL_API_KEY", "k")
    _patch(monkeypatch)
    first = crawl(cfg, tmp_path)
    monkeypatch.delenv("FIRECRAWL_API_KEY")
    calls = _patch(monkeypatch)
    assert crawl(cfg, tmp_path) == first
    assert calls == []


def test_missing_key_raises(cfg, tmp_path, monkeypatch):
    monkeypatch.delenv("FIRECRAWL_API_KEY", raising=False)
    calls = _patch(monkeypatch)
    with pytest.raises(RuntimeError):
        crawl(cfg, tmp_path)
    assert calls == []


def test_too_few_writes_nothing(cfg, tmp_path, monkeypatch):
    monkeypatch.setenv("FIRECRAWL_API_KEY", "k")
    _patch(monkeypatch, pages=2)
    with pytest.raises(RuntimeError):
        crawl(cfg, tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_off_topic_tags_are_skipped(cfg, tmp_path, monkeypatch):
    monkeypatch.setenv("FIRECRAWL_API_KEY", "k")
    _patch(monkeypatch, tag="roofing")
    with pytest.raises(RuntimeError):
        crawl(cfg, tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_retries_429(cfg, tmp_path, monkeypatch):
    monkeypatch.setenv("FIRECRAWL_API_KEY", "k")
    calls = _patch(monkeypatch, fail_first=1)
    assert crawl(cfg, tmp_path) == cfg.phrasing.max_questions
    assert calls[0].url == calls[1].url
