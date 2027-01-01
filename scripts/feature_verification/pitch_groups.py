"""The three pitch groups of feature 05, put into the model's existing pitch-type columns."""

import numpy as np

from missed_call_chase.design import TYPES

NAMES = ["fastball", "breaking", "offspeed", "other"]
GROUP = {"FF": 0, "SI": 0, "FC": 0, "SL": 1, "ST": 1, "SV": 1, "CU": 1, "KC": 1, "CH": 2, "FS": 2, "KN": 3, "other": 3}
COLUMN = ["FF", "SL", "CH", "other"]  # the type column that stands for each group; FF is the reference


def group_types(d):
    """Return the group of each pitch and a copy of `d` whose type code has one value per group."""
    group = np.array([GROUP[t] for t in TYPES])[d["type_code"]]
    return group, d.assign(type_code=np.array([TYPES.index(c) for c in COLUMN])[group])
