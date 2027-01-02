"""Holm correction over every test of the project: results.csv, first_pitch_distance.csv and the earlier designs."""

import numpy as np
import pandas as pd

from missed_call_chase.design import ROOT

OUT = ROOT / "outputs/tables"


def holm(p):
    """Holm-adjusted p-values, in the order given."""
    p = np.asarray(p, float)
    order = np.argsort(p, kind="stable")
    adjusted = np.empty(len(p))
    adjusted[order] = np.minimum(np.maximum.accumulate(p[order] * np.arange(len(p), 0, -1)), 1)
    return adjusted


def main():
    tables = {f: pd.read_csv(OUT / f) for f in ("results.csv", "first_pitch_distance.csv")}
    tested = {f: t["test"].notna() for f, t in tables.items()}
    earlier = pd.read_csv(ROOT / "data/reference/earlier_tests.csv")["p"]
    ps = [t.loc[tested[f], "p"] for f, t in tables.items()]
    adjusted = holm(pd.concat([*ps, earlier]))
    print("tests in the Holm correction:", len(adjusted))
    for f, t in tables.items():
        k = tested[f]
        t["p_holm"] = np.nan
        t.loc[k, "p_holm"], adjusted = adjusted[:k.sum()], adjusted[k.sum():]
        t.to_csv(OUT / f, index=False)
        print(t.loc[k, ["test", "p", "p_holm"]].to_string(index=False, float_format="{:.3g}".format))


if __name__ == "__main__":
    main()
