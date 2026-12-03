from pointbreak.rejections import log_rejection


def test_identical_rows_are_written_once(tmp_path):
    path = tmp_path / "rejections.jsonl"
    log_rejection("trivial_answer", None, "share 0.9", path)
    log_rejection("trivial_answer", None, "share 0.9", path)
    log_rejection("trivial_answer", None, "share 0.1", path)
    assert len(path.read_text().splitlines()) == 2
