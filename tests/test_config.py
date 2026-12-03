from pointbreak.config import load_config


def test_config_loads():
    cfg = load_config()
    assert cfg.family == "pipenet"
    assert list(cfg.params) == ["n_pipes", "crossing_rate", "degradation"]
    assert cfg.search.lambda_ == 1.0
    assert cfg.emit.reference in cfg.models
    assert cfg.vision_models() == ["haiku", "luna"]
