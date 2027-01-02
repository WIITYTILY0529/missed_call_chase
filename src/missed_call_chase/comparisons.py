"""Later chasing after the same taken pitch, called a strike (wrong) or a ball (correct)."""

import numpy as np
import pandas as pd

from missed_call_chase.labels import HALF_PLATE_IN
from missed_call_chase.pitches import WRONG_MIN_IN

EVENT_BINS = [WRONG_MIN_IN, 1.5, 2, 2.5, 3, 4, 6, np.inf]
EDGE_CELLS = 4 * (len(EVENT_BINS) - 1)
BANDS = [0, 3, 6, 12, np.inf]
BAND_NAMES = ["0-3", "3-6", "6-12", "12+"]
ALONG = 5
EVENT_CELLS = 4 * 7 * ALONG


def along_edge(d):
    """Position along the missed edge: 0-4, from below/away of the zone to above/inside of it."""
    across = (d["x_in"] + HALF_PLATE_IN) / (2 * HALF_PLATE_IN)
    side_edge = d["side_code"].isin([0, 1])  # inside, away
    return np.digitize(np.where(side_edge, d["z_rel"], across), [0, 1 / 3, 2 / 3, 1])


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


class EdgeContrast:
    """Wrong minus correct within event cells, from sums per batter so a bootstrap only reweights."""

    def __init__(self, p, batters):
        self.nb = len(batters)
        self.shape = (self.nb, EDGE_CELLS, 2, 2)
        self.key = ((np.searchsorted(batters, p["batter"]) * EDGE_CELLS + p["cell"]) * 2 + p["wrong"]) * 2 + p["same"]
        self.key = self.key.to_numpy()
        self.n = np.bincount(self.key, minlength=self.nb * EDGE_CELLS * 4).reshape(self.nb, -1)

    def set_values(self, v):
        self.v = np.bincount(self.key, v, self.nb * EDGE_CELLS * 4).reshape(self.nb, -1)
        return self

    def estimate(self, w=None):
        w = np.ones(self.nb) if w is None else w
        n, v = ((w @ a).reshape(EDGE_CELLS, 2, 2) for a in (self.n, self.v))
        r = {}
        for name, k in (("same_edge", [1]), ("other_edges", [0]), ("all_later", [0, 1])):
            nk, vk = n[:, :, k].sum(2), v[:, :, k].sum(2)
            ok = (nk > 0).all(1)
            weight = nk[ok, 1] / nk[ok, 1].sum()
            after_ball, after_wrong = ((vk[ok, g] / nk[ok, g] * weight).sum() for g in (0, 1))
            r |= {f"{name}_after_wrong": after_wrong, f"{name}_after_ball": after_ball,
                  f"{name}_diff": after_wrong - after_ball}
        return r


def pair_with_distance(d, later, columns):
    """One row per event and later out-of-zone pitch, with the distance between them in inches."""
    e = find_events(d)
    where = d.loc[e.index]
    e["cell"] = e["cell"] * ALONG + along_edge(where)
    e["event_x"], e["event_z"], e["event_margin"] = where["x_in"], where["z_in"], where["margin"]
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


FIRST_PITCH_GROUPS = ["1-1.5", "1.5-2", "2-2.5", "2.5-3", "3-4", "4+"]
SLOPE = "per inch"


def first_pitch_group(cell):
    """Index in FIRST_PITCH_GROUPS of a cell from `pair_with_distance`; the two farthest bins are joined."""
    return np.minimum(cell // ALONG % (len(EVENT_BINS) - 1), len(FIRST_PITCH_GROUPS) - 1)


class FirstPitchContrast:
    """Wrong minus correct within event cells, by how far outside the zone the first pitch was."""

    def __init__(self, p, batters, column):
        self.nb = len(batters)
        key = ((np.searchsorted(batters, p["batter"]) * EVENT_CELLS + p["cell"]) * 2 + p["wrong"]).to_numpy()
        v, near = p[column].to_numpy(float), p["band"].eq(0).to_numpy()
        self.sums = {name: [np.bincount(key[k], x, self.nb * EVENT_CELLS * 2).reshape(self.nb, -1) for x in (None, v[k])]
                     for name, k in (("all later", np.ones(len(p), bool)), ("within 3 in", near))}
        self.group = first_pitch_group(np.arange(EVENT_CELLS))
        wrong = p[p["wrong"].eq(1)]
        self.inches = wrong.groupby(first_pitch_group(wrong["cell"]))["event_margin"].mean().to_numpy()

    def estimate(self, w=None):
        w = np.ones(self.nb) if w is None else w
        r = {}
        for name, sums in self.sums.items():
            n, v = ((w @ a).reshape(EVENT_CELLS, 2) for a in sums)
            diff, size = np.zeros(len(FIRST_PITCH_GROUPS)), np.zeros(len(FIRST_PITCH_GROUPS))
            for g, label in enumerate(FIRST_PITCH_GROUPS):
                ok = (self.group == g) & (n > 0).all(1)
                size[g] = n[ok, 1].sum()
                ball, wrong = ((v[ok, k] / n[ok, k] * n[ok, 1]).sum() / size[g] for k in (0, 1))
                diff[g] = wrong - ball
                r |= {(name, label, "after_wrong"): wrong, (name, label, "after_ball"): ball, (name, label, "diff"): diff[g]}
            x = size * (self.inches - size @ self.inches / size.sum())
            r[name, SLOPE, "diff"] = x @ diff / (x @ self.inches)
        return r
