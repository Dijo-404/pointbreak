import numpy as np

NAMES = (
    "Kitchen sink",
    "Bathtub",
    "Shower",
    "Toilet",
    "Washing machine",
    "Dishwasher",
    "Garden tap",
    "Bathroom basin",
    "Water heater",
    "Ice maker",
    "Laundry tub",
    "Utility sink",
)


def assign_names(labels: list[str], rng: np.random.Generator) -> dict[str, str]:
    order = rng.permutation(len(NAMES))
    return {label: NAMES[i] for label, i in zip(labels, order)}
