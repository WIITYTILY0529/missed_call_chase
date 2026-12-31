"""Later chasing after the same taken pitch, called a strike (wrong) or a ball (correct)."""

import numpy as np
import pandas as pd

from missed_call_chase.design import MARGIN_BINS
from missed_call_chase.same_pa import COMPARISON, WRONG_MIN_IN, SamePA

EVENT_BINS = [WRONG_MIN_IN, 1.5, 2, 2.5, 3, 4, 6, np.inf]
CELLS = 4 * (len(EVENT_BINS) - 1)


def expected_swing(d):
    """Expected swing for out-of-zone pitches: reference model plus a count x edge x distance correction."""
    m = SamePA(d, d["status"].ne(COMPARISON).astype(int)).set_swings(d["swing"])
    e = m.expected()
    cell = ((d["balls"] * 3 + d["strikes"]) * 36 + d["side_code"] * 9
            + np.digitize(d["margin"], MARGIN_BINS[1:-1], right=True)).to_numpy()
    free, rest = d["status"].eq(COMPARISON).to_numpy(), d["swing"].to_numpy() - e
    out = e.copy()
    for f in np.unique(m.fold):
        use = free & (m.fold != f)
        n = np.bincount(cell[use], minlength=432)
        mean = np.bincount(cell[use], rest[use], 432) / np.maximum(n, 1)
        out[m.fold == f] += mean[cell[m.fold == f]]
    return out


def find_events(d):
    """Taken pitches over 1 inch outside with no earlier wrong call. `d` holds every pitch, exposed."""
    m = d["margin"].to_numpy(float)
    k = (m > WRONG_MIN_IN) & d["swing"].eq(0).to_numpy() & d["eligible"].to_numpy(bool) & d["status"].le(0).to_numpy()
    e = d.loc[k, ["pa", "pitch_number"]].rename(columns={"pitch_number": "event_pitch"})
    e["cell"] = d.loc[k, "side_code"] * (len(EVENT_BINS) - 1) + np.digitize(m[k], EVENT_BINS[1:-1], right=True)
    e["event_side"], e["wrong"] = d.loc[k, "side_code"], d.loc[k, "called_strike"].astype(int)
    return e


def pair(events, later, columns):
    """One row per event and later out-of-zone pitch in the same plate appearance."""
    p = events.merge(later[["pa", "pitch_number", "side_code", *columns]], on="pa")
    p = p[p["pitch_number"] > p["event_pitch"]]
    return p.assign(same=(p["side_code"] == p["event_side"]).astype(int))


class Contrast:
    """Wrong minus correct within event cells, from sums per batter so a bootstrap only reweights."""

    def __init__(self, p, batters):
        self.nb = len(batters)
        self.shape = (self.nb, CELLS, 2, 2)
        self.key = ((np.searchsorted(batters, p["batter"]) * CELLS + p["cell"]) * 2 + p["wrong"]) * 2 + p["same"]
        self.key = self.key.to_numpy()
        self.n = np.bincount(self.key, minlength=self.nb * CELLS * 4).reshape(self.nb, -1)

    def set_values(self, v):
        self.v = np.bincount(self.key, v, self.nb * CELLS * 4).reshape(self.nb, -1)
        return self

    def estimate(self, w=None):
        w = np.ones(self.nb) if w is None else w
        n, v = ((w @ a).reshape(CELLS, 2, 2) for a in (self.n, self.v))
        r = {}
        for name, k in (("same_edge", [1]), ("other_edges", [0]), ("all_later", [0, 1])):
            nk, vk = n[:, :, k].sum(2), v[:, :, k].sum(2)
            ok = (nk > 0).all(1)
            weight = nk[ok, 1] / nk[ok, 1].sum()
            after_ball, after_wrong = ((vk[ok, g] / nk[ok, g] * weight).sum() for g in (0, 1))
            r |= {f"{name}_after_wrong": after_wrong, f"{name}_after_ball": after_ball,
                  f"{name}_diff": after_wrong - after_ball}
        return r
