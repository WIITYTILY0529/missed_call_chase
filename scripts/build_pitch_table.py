"""Build one labelled pitch table per season from the shared Statcast archive."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd

from missed_call_chase.labels import MIN_BATTER_PITCHES, PA, add_prior_call, add_swing, add_zone_margin

ROOT = Path(__file__).resolve().parents[1]
SEASONS = range(2015, 2026)
FLOATS = ["plate_x", "plate_z", "sz_top", "sz_bot", "release_speed"]
COLUMNS = [*PA, "pitch_number", "batter", "game_type", "stand", "p_throws", "balls", "strikes",
           "pitch_type", "description", "des", *FLOATS]
KEEP = [*PA, "pitch_number", "batter", "stand", "p_throws", "balls", "strikes", "pitch_type",
        "release_speed", "margin", "side", "x_in", "z_in", "z_rel", "called_strike", "swing", "eligible", "prior_strike", "prior_ball",
        "later_strike", "far_strike_before"]


def build(season, pitches):
    files = sorted(Path(pitches, str(season)).glob("*/*.parquet"))
    if not files:
        raise FileNotFoundError(f"no Statcast files for {season} in {pitches}")
    parts = [pd.read_parquet(f, columns=COLUMNS) for f in files]
    d = pd.concat([p[p["game_type"].eq("R")] for p in parts if len(p)], ignore_index=True)
    d[FLOATS] = d[FLOATS].astype("float64")
    regular = len(d)
    if d.duplicated([*PA, "pitch_number"]).any():
        raise ValueError(f"duplicate pitches in {season}")
    d = d[d.groupby("batter")["batter"].transform("size") >= MIN_BATTER_PITCHES]
    d = add_prior_call(add_swing(add_zone_margin(d)))
    d["called_strike"] = d["description"].eq("called_strike")
    swings = d[d["swing"].eq(1) & d["eligible"] & d["margin"].notna()]
    result = np.where(swings["description"].eq("foul"), "foul",
                      np.where(swings["description"].str.startswith("hit_into_play"), "in_play", "whiff"))
    swings.groupby([swings["margin"].gt(0).rename("out"), (swings["balls"] * 3 + swings["strikes"]).rename("count"),
                    pd.Series(result, swings.index, name="result")]).size().rename("n").reset_index().to_parquet(
        ROOT / f"data/interim/swing_results_{season}.parquet", index=False)
    d[KEEP].to_parquet(ROOT / f"data/interim/pitches_{season}.parquet", index=False)
    out = d["margin"].gt(0)
    return {
        "season": season, "regular_season_pitches": regular, "after_batter_minimum": len(d),
        "missing_location": int(d["margin"].isna().sum()), "out_of_zone": int(out.sum()),
        "out_of_zone_excluded": int((out & ~d["eligible"]).sum()),
        "analysed": int((out & d["eligible"]).sum()),
        "batters": d.loc[out & d["eligible"], "batter"].nunique(),
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pitches", required=True, help="Statcast archive root (YYYY/MM/*.parquet)")
    args = p.parse_args()
    (ROOT / "data/interim").mkdir(parents=True, exist_ok=True)
    (ROOT / "outputs/tables").mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(4) as pool:
        checks = pd.DataFrame(pool.map(partial(build, pitches=args.pitches), SEASONS))
    checks.to_csv(ROOT / "outputs/tables/pitch_table_checks.csv", index=False)
    print(checks.to_string(index=False))


if __name__ == "__main__":
    main()
