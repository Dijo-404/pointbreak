from pointbreak.harness.parse import parse, score


def test_parse_takes_last_answer_line():
    text = "ANSWER: F1\nthinking again\nANSWER: F2, f5"
    assert parse(text) == ["F2", "F5"]


def test_parse_none_and_failure():
    assert parse("reasoning\nANSWER: NONE") == []
    assert parse("no final line") is None
    assert parse("ANSWER: F1 and F2") is None


def test_parse_deduplicates_and_sorts():
    assert parse("ANSWER: F3, F1, F3") == ["F1", "F3"]


def test_score_exact_and_jaccard():
    assert score(["F1", "F2"], ["F1", "F2"]) == (True, 1.0)
    assert score(["F1"], ["F1", "F2"]) == (False, 0.5)
    assert score(None, ["F1"]) == (False, 0.0)
    assert score([], []) == (True, 1.0)


def test_parse_lamp_and_valve_labels():
    assert parse("ANSWER: L2, L1") == ["L1", "L2"]
    assert parse("ANSWER: v5, V2") == ["V2", "V5"]
