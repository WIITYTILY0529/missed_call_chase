"""First check: does count affect swing rate on out-of-zone pitches, overall and by season?

Swing rates are never split by wrong and correct calls here (docs/PLAN.md).
"""

import numpy as np
import pandas as pd

from missed_call_chase.design import COUNTS, ROOT, SEASONS, design, load
from missed_call_chase.model import clustered_rate, fit

def summarise(label, frames, blocks):
    d = pd.concat([f[["count", "swing", "batter"]] for f in frames], ignore_index=True)
    beta, v = fit(blocks)
    b = beta.reindex(COUNTS, fill_value=0.0)
    share = d["count"].value_counts(normalize=True).reindex(COUNTS, fill_value=0.0)
    rows = []
    for c in COUNTS:
        x = d[d["count"].eq(c)]
        rate, se = clustered_rate(x["swing"], x["batter"])
        dse = np.sqrt(v.loc[c, c]) if c in v.index else 0.0
        rows.append({
            "season": label, "count": c, "pitches": len(x), "swings": int(x["swing"].sum()),
            "raw_rate": rate, "raw_low": rate - 1.96 * se, "raw_high": rate + 1.96 * se,
            "adjusted_rate": d["swing"].mean() + b[c] - (share * b).sum(),
            "adjusted_diff_vs_0-0": b[c], "diff_low": b[c] - 1.96 * dse, "diff_high": b[c] + 1.96 * dse,
        })
    return rows


def balance(label, frames, raw_rate):
    """Count mix after wrong and correct calls. Uses no swings from these groups."""
    d = pd.concat([f[["count", "prior_strike", "prior_ball"]] for f in frames], ignore_index=True)
    rows = []
    for test, col in (("A", "prior_strike"), ("B", "prior_ball")):
        n = pd.crosstab(d["count"], d[col]).reindex(COUNTS, fill_value=0)
        share = n / n.sum()
        gap = share["wrong"] - share["correct"]
        for c in COUNTS:
            rows.append({
                "season": label, "test": test, "count": c, "n_wrong": n.loc[c, "wrong"],
                "n_correct": n.loc[c, "correct"], "share_wrong": share.loc[c, "wrong"],
                "share_correct": share.loc[c, "correct"], "share_gap": gap[c],
                # Raw A/B gap that the count mix alone would create, from overall swing rates by count
                "swing_gap_from_mix": (gap * raw_rate).sum(),
            })
    return rows


def main():
    frames = [load(s) for s in SEASONS]
    blocks = [(design(f), f["swing"], f["batter"], f["batter"]) for f in frames]
    rates = [r for s, f, b in zip(SEASONS, frames, blocks) for r in summarise(s, [f], [b])]
    rates = pd.DataFrame(summarise("all", frames, blocks) + rates)
    overall = rates[rates["season"].eq("all")].set_index("count")["raw_rate"]
    mix = balance("all", frames, overall)
    for s, f in zip(SEASONS, frames):
        mix += balance(s, [f], rates[rates["season"].eq(s)].set_index("count")["raw_rate"])
    mix = pd.DataFrame(mix)
    rates.to_csv(ROOT / "outputs/tables/count_swing_rates.csv", index=False)
    mix.to_csv(ROOT / "outputs/tables/count_balance.csv", index=False)

    print(rates[rates["season"].eq("all")].round(4).to_string(index=False))
    for c in ("raw_rate", "adjusted_rate"):
        print(c); print(rates.pivot(index="season", columns="count", values=c).round(3).to_string())
    print(mix[mix["season"].eq("all")].round(4).to_string(index=False))
    print(mix.drop_duplicates(["season", "test"]).pivot(index="season", columns="test", values="swing_gap_from_mix").round(4))


if __name__ == "__main__":
    main()
