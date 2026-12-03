from pointbreak.seeds import task_seed


def test_task_seed_is_stable():
    a = task_seed("pipenet", (0.5, 0.3, 0.8), 0, 20261206)
    assert a == task_seed("pipenet", (0.5, 0.3, 0.8), 0, 20261206)


def test_task_seed_changes_with_each_input():
    base = task_seed("pipenet", (0.5, 0.3, 0.8), 0, 1)
    assert base != task_seed("pipenet", (0.5, 0.3, 0.8), 1, 1)
    assert base != task_seed("pipenet", (0.5, 0.3, 0.8), 0, 2)
    assert base != task_seed("pipenet", (0.5, 0.3, 0.9), 0, 1)
    assert base != task_seed("other", (0.5, 0.3, 0.8), 0, 1)
