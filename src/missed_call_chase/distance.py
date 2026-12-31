"""Later chasing by distance from a taken pitch, called a strike (wrong) or a ball (correct)."""

import numpy as np
import pandas as pd

from missed_call_chase.design import MARGIN_BINS
from missed_call_chase.labels import HALF_PLATE_IN
from missed_call_chase.same_pa import COMPARISON, SamePA
from missed_call_chase.same_take import find_events

BANDS = [0, 3, 6, 12, np.inf]
BAND_NAMES = ["0-3", "3-6", "6-12", "12+"]
ALONG = 5
EVENT_CELLS = 4 * 7 * ALONG
PRIOR_PITCHES = 20


def along_edge(d):
    """Position along the missed edge: 0-4, from below/away of the zone to above/inside of it."""
    across = (d["x_in"] + HALF_PLATE_IN) / (2 * HALF_PLATE_IN)
    side_edge = d["side_code"].isin([0, 1])  # inside, away
    return np.digitize(np.where(side_edge, d["z_rel"], across), [0, 1 / 3, 2 / 3, 1])


def expected_swing(d):
    """Reference model plus a held-out correction by count, edge, distance outside and position along the edge."""
    m = SamePA(d, d["status"].ne(COMPARISON).astype(int)).set_swings(d["swing"])
    e = m.expected()
    outside = np.digitize(d["margin"], MARGIN_BINS[1:-1], right=True)
    cell = (((d["balls"] * 3 + d["strikes"]) * 4 + d["side_code"]) * 9 + outside).to_numpy() * ALONG + along_edge(d)
    size = 12 * 36 * ALONG
    free, rest, out = d["status"].eq(COMPARISON).to_numpy(), d["swing"].to_numpy() - e, e.copy()
    for f in np.unique(m.fold):
        use, target = free & (m.fold != f), m.fold == f
        mean = np.bincount(cell[use], rest[use], size) / (np.bincount(cell[use], minlength=size) + PRIOR_PITCHES)
        out[target] += mean[cell[target]]
    return out


def pair_with_distance(d, later, columns):
    """One row per event and later out-of-zone pitch, with the distance between them in inches."""
    e = find_events(d)
    where = d.loc[e.index]
    e["cell"] = e["cell"] * ALONG + along_edge(where)
    e["event_x"], e["event_z"] = where["x_in"], where["z_in"]
    p = e.merge(later[["pa", "pitch_number", "side_code", "x_in", "z_in", *columns]], on="pa")
    p = p[p["pitch_number"] > p["event_pitch"]]
    distance = np.hypot(p["x_in"] - p["event_x"], p["z_in"] - p["event_z"])
    return p.assign(distance=distance, band=np.digitize(distance, BANDS[1:-1], right=True),
                    same=(p["side_code"] == p["event_side"]).astype(int))


class DistanceContrast:
    """Wrong minus correct within event cells, by distance band; sums per batter for the bootstrap."""

    def __init__(self, p, batters):
        self.nb, self.size = len(batters), EVENT_CELLS * 2 * 2 * len(BAND_NAMES)
        key = ((np.searchsorted(batters, p["batter"]) * EVENT_CELLS + p["cell"]) * 2 + p["wrong"]) * 2 + p["same"]
        self.key = (key * len(BAND_NAMES) + p["band"]).to_numpy()
        self.n = np.bincount(self.key, minlength=self.nb * self.size).reshape(self.nb, -1)

    def set_values(self, v):
        self.v = np.bincount(self.key, v, self.nb * self.size).reshape(self.nb, -1)
        return self

    def estimate(self, w=None):
        w = np.ones(self.nb) if w is None else w
        n, v = ((w @ a).reshape(EVENT_CELLS, 2, 2, len(BAND_NAMES)) for a in (self.n, self.v))
        r = {}
        for edge, k in (("any", [0, 1]), ("same", [1]), ("other", [0])):
            for b, band in enumerate(BAND_NAMES):
                nk, vk = n[:, :, k, b].sum(2), v[:, :, k, b].sum(2)
                ok = (nk > 0).all(1)
                weight = nk[ok, 1] / nk[ok, 1].sum()
                ball, wrong = ((vk[ok, g] / nk[ok, g] * weight).sum() for g in (0, 1))
                r |= {(edge, band, "after_wrong"): wrong, (edge, band, "after_ball"): ball, (edge, band, "diff"): wrong - ball}
        r["any", "0-3 minus 12+", "diff"] = r["any", "0-3", "diff"] - r["any", "12+", "diff"]
        return r
