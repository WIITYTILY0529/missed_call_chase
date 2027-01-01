"""Do wrong-call and comparison pitches come from different mixes of pitcher hand? (docs/PLAN.md, amendment 6)

Uses no swing after a wrong call. The possible shift multiplies the mix by the gaps measured on comparison
pitches in feature 07, after removing what the model's pitch group by location values already hold.
"""

import numpy as np
import pandas as pd

from missed_call_chase.design import MARGIN_BINS, ROOT, SEASONS, SIDES, TYPES
from missed_call_chase.distance import DistanceContrast, pair_with_distance
from missed_call_chase.revised import GROUP
from missed_call_chase.same_pa import COMPARISON, OTHER_EDGE, SAME_EDGE, analysed, load_all
from missed_call_chase.same_take import Contrast, find_events, pair

OUT = ROOT / "outputs/tables/revised_model"
NAMES = ["fastball", "breaking", "offspeed", "other"]


def main():
    d = load_all(ROOT, SEASONS)
    out = analysed(d)
    status = out["status"].to_numpy()
    out["group"] = np.array([GROUP[t] for t in TYPES])[out["type_code"]]
    t = out[out["status"].ge(0) & out["group"].lt(3)]
    t = t.assign(edge=np.array(SIDES)[t["side_code"]], pitch_group=np.array(NAMES)[t["group"]], after=np.where(t["status"].gt(0), "wrong_call", "comparison"))
    parts = [t.assign(edge="all", pitch_group="all"), t.assign(pitch_group="all"), t]
    mix = pd.concat([p.groupby(["edge", "pitch_group", "after"])["same_hand"].agg(["size", "mean"]).unstack() for p in parts])
    mix.columns = [f"{'pitches' if a == 'size' else 'same_hand_share'}_{b}" for a, b in mix.columns]
    mix["difference"] = mix["same_hand_share_wrong_call"] - mix["same_hand_share_comparison"]
    mix.to_csv(OUT / "hand_mix.csv")
    print(mix.round(3).to_string())

    gap = pd.read_csv(ROOT / "outputs/tables/feature_verification/07_same_hand/A_same_batter_gap.csv").query("batters == 'average'").set_index("pitches")["points"] / 100
    table = np.array([[gap[f"{g}, {s}"] for s in SIDES] for g in NAMES[:3]] + [[0] * 4])
    loc = ((out["group"] * 4 + out["side_code"]) * 9 + np.digitize(out["margin"], MARGIN_BINS[1:-1], right=True)).to_numpy()
    free = status == COMPARISON
    usual = np.bincount(loc[free], out["same_hand"][free], 144) / np.maximum(np.bincount(loc[free], minlength=144), 1)
    out["hand"] = table[out["group"], out["side_code"]] * (out["same_hand"] - usual[loc])
    h = out["hand"].to_numpy()
    shift = {"3 same edge": h[status == SAME_EDGE].mean() - h[status == OTHER_EDGE].mean()}
    p = pair(find_events(d), out, ["batter", "hand"])
    r = Contrast(p, np.unique(p["batter"])).set_values(p["hand"]).estimate()
    shift |= {"4 same edge": r["same_edge_diff"], "4 all later": r["all_later_diff"]}
    p = pair_with_distance(d, out, ["batter", "hand"])
    r = DistanceContrast(p, np.unique(p["batter"])).set_values(p["hand"]).estimate()
    shift |= {"5 any 0-3": r["any", "0-3", "diff"], "5 any 0-3 minus 12+": r["any", "0-3 minus 12+", "diff"]}
    s = pd.Series(shift, name="possible_shift")
    s.to_csv(OUT / "hand_shift.csv", index_label="measure")
    print("possible shift of each test from pitcher hand, points\n" + (s * 100).round(3).to_string())


if __name__ == "__main__":
    main()
