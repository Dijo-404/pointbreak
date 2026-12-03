from pointbreak.build import decode, encode, task_id
from pointbreak.config import load_config


def test_decode_rounds_int_dials():
    specs = load_config().params
    low = {"n_pipes": 8, "crossing_rate": 0.0, "degradation": 0.0}
    high = {"n_pipes": 48, "crossing_rate": 0.6, "degradation": 1.0}
    assert decode((0.0, 0.0, 0.0), specs) == low
    assert decode((1.0, 1.0, 1.0), specs) == high
    assert isinstance(decode((0.51, 0.5, 0.5), specs)["n_pipes"], int)


def test_encode_inverts_decode_for_float_dials():
    specs = load_config().params
    x = encode({"n_pipes": 28, "crossing_rate": 0.3, "degradation": 0.5}, specs)
    assert x == (0.5, 0.5, 0.5)


def test_task_id_depends_on_flip():
    params = {"n_pipes": 8}
    assert task_id("pipenet", params, 0, 1, None) != task_id("pipenet", params, 0, 1, "V1")
    assert len(task_id("pipenet", params, 0, 1, None)) == 16
