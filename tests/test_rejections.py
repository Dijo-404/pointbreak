import pytest

from pointbreak import rejections
from pointbreak.rejections import log_rejection


def test_identical_rows_are_written_once(tmp_path):
    path = tmp_path / "rejections.jsonl"
    log_rejection("trivial_answer", None, "share 0.9", path)
    log_rejection("trivial_answer", None, "share 0.9", path)
    log_rejection("trivial_answer", None, "share 0.1", path)
    assert len(path.read_text().splitlines()) == 2


def test_muted_skips_writes_and_restores(tmp_path):
    path = tmp_path / "rejections.jsonl"
    with rejections.muted():
        log_rejection("trivial_answer", None, "share 0.9", path)
    assert not path.exists()
    log_rejection("trivial_answer", None, "share 0.9", path)
    assert path.exists()


def test_muted_restores_after_error():
    with pytest.raises(RuntimeError), rejections.muted():
        raise RuntimeError
    assert rejections.quiet is False
