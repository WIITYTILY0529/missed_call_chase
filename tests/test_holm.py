import sys

import numpy as np

from missed_call_chase.design import ROOT

sys.path.insert(0, str(ROOT / "scripts"))
from holm import holm


def test_holm_by_hand():
    # Sorted: 0.01*4, 0.02*3, 0.03*2 (raised to 0.06), 0.5*1
    assert np.allclose(holm([0.5, 0.01, 0.03, 0.02]), [0.5, 0.04, 0.06, 0.06])
    assert np.allclose(holm([0.9, 0.8]), [1, 1])
