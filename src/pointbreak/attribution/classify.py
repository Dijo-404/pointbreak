CLASSES = ["crossing_as_joint", "valve_ignored", "valve_misread", "label_error", "other"]


def alternatives(scene: dict) -> dict[str, list[list[str]]]:
    raise NotImplementedError


def classify(scene: dict, predicted: list[str]) -> str:
    raise NotImplementedError
