import json
from pathlib import Path

from pointbreak.checks.handcheck import handcheck_sheet

TIER_COUNTS = {"easy": 3, "frontier": 3, "beyond": 3}


def make_task(root: Path, tier: str, task_id: str, answer: list[str]) -> Path:
    folder = root / tier / task_id
    folder.mkdir(parents=True)
    (folder / "image.png").write_bytes(b"png")
    (folder / "task.json").write_text(
        json.dumps({"task_id": task_id, "tier": tier, "answer": answer}, indent=2, sort_keys=True)
    )
    return folder


def make_benchmark(root: Path) -> Path:
    for tier, count in TIER_COUNTS.items():
        for i in range(count):
            folder = make_task(root, tier, f"{tier}{i}", [f"F{i + 1}", "F10"] if i else [])
            if tier == "frontier":
                twin = folder / "twin"
                twin.mkdir()
                (twin / "image.png").write_bytes(b"png")
                twin_task = {"task_id": "twin", "tier": "frontier", "answer": []}
                (twin / "task.json").write_text(json.dumps(twin_task))
    return root


def table_rows(sheet: str) -> list[list[str]]:
    rows = [
        line
        for line in sheet.splitlines()
        if line.startswith("| ") and "task_id" not in line and "---" not in line
    ]
    return [[cell.strip() for cell in row.strip("|").split("|")] for row in rows]


def test_exactly_n_rows(tmp_path):
    bench = make_benchmark(tmp_path)
    assert len(table_rows(handcheck_sheet(bench, 5, 0))) == 5


def test_all_tasks_when_fewer_exist(tmp_path):
    bench = make_benchmark(tmp_path)
    assert len(table_rows(handcheck_sheet(bench, 50, 0))) == 9


def test_every_tier_represented_when_n_at_least_three(tmp_path):
    bench = make_benchmark(tmp_path)
    for seed in range(5):
        tiers = {row[1] for row in table_rows(handcheck_sheet(bench, 3, seed))}
        assert tiers == {"easy", "frontier", "beyond"}


def test_round_robin_tier_order(tmp_path):
    rows = table_rows(handcheck_sheet(make_benchmark(tmp_path), 5, 0))
    assert [row[1] for row in rows] == ["easy", "frontier", "beyond", "easy", "frontier"]


def test_seeded_selection_pinned(tmp_path):
    rows = table_rows(handcheck_sheet(make_benchmark(tmp_path), 9, 0))
    assert [row[0] for row in rows] == [
        "easy2",
        "frontier2",
        "beyond2",
        "easy0",
        "frontier1",
        "beyond0",
        "easy1",
        "frontier0",
        "beyond1",
    ]


def test_uneven_tiers_skip_exhausted_tier(tmp_path):
    for tier, count in {"easy": 3, "frontier": 3, "beyond": 1}.items():
        for i in range(count):
            make_task(tmp_path, tier, f"{tier}{i}", [])
    tiers = [row[1] for row in table_rows(handcheck_sheet(tmp_path, 7, 0))]
    assert tiers == ["easy", "frontier", "beyond", "easy", "frontier", "easy", "frontier"]


def test_twins_never_listed(tmp_path):
    bench = make_benchmark(tmp_path)
    sheet = handcheck_sheet(bench, 9, 0)
    assert "twin" not in sheet
    assert len(table_rows(sheet)) == 9


def test_same_seed_identical_and_different_seed_changes_selection(tmp_path):
    bench = make_benchmark(tmp_path)
    assert handcheck_sheet(bench, 4, 7) == handcheck_sheet(bench, 4, 7)
    picks = [tuple(row[0] for row in table_rows(handcheck_sheet(bench, 4, s))) for s in range(20)]
    assert len(set(picks)) > 1


def test_empty_answer_shows_none_and_answers_sorted_numerically(tmp_path):
    bench = make_benchmark(tmp_path)
    make_task(bench, "beyond", "zz", ["F10", "F2", "F1"])
    sheet = handcheck_sheet(bench, 10, 0)
    assert "| NONE |" in sheet
    assert "| F1, F2, F10 |" in sheet


def test_protocol_and_header_present(tmp_path):
    sheet = handcheck_sheet(make_benchmark(tmp_path), 3, 0)
    assert sheet.startswith("# Hand check sheet\n")
    assert "Trace the plan by hand from the image alone" in sheet
    assert "`ANSWER: F1, F3` or `ANSWER: NONE`" in sheet
    assert "| task_id | tier | image | stored answer | traced answer | match | notes |" in sheet
    assert sheet.endswith("\n")


def test_last_three_columns_empty_and_paths_relative(tmp_path):
    bench = make_benchmark(tmp_path)
    sheet = handcheck_sheet(bench, 9, 0)
    for row in table_rows(sheet):
        tier, image = row[1], row[2]
        assert image == f"{tier}/{row[0]}/image.png"
        assert row[4:] == ["", "", ""]
    assert str(tmp_path) not in sheet
    assert "\\" not in sheet
