# Missed Call Chase

Tests whether batters swing more often at out-of-zone pitches after an incorrect umpire call earlier in the same plate appearance (PA).

**Key result:** after a ball is wrongly called a strike, batters swing at 1.07 percentage points more out-of-zone pitches than after a correct strike, with count, batter and pitch held equal (95% CI 0.78 to 1.35). But the same comparison on pitches *before* the call shows a gap just as large (+1.63, or +1.11 for pitches more than 3 inches outside). The two groups already differed, so this result does not show that the wrong call caused the extra swings (`outputs/tables/wrong_call_results.csv`).

![Swing gap after and before a wrong strike call](outputs/figures/wrong_call_effect.png)

**First check, done:** count changes how often batters chase. With batter, season and pitch held equal, they swing at 14.0% of out-of-zone pitches at 0-0 and 38.4–44.8% with two strikes (`outputs/tables/count_swing_rates.csv`). The test therefore controls for count.

![Swing rate on out-of-zone pitches by count, season and batter](outputs/figures/count_check.png)

## Research question

With count, pitch and batter held equal, does an earlier incorrect call change the chance that the batter swings at a later out-of-zone pitch in the same PA?

## Data

| Input | Source | Location |
| --- | --- | --- |
| Statcast pitch-by-pitch Parquet | Baseball Savant | not included; the archive layout is `YYYY/MM/statcast_YYYY_MM.parquet` |

Scope: regular seasons 2015–2025, batters with at least 100 pitches in the season. Bunts, pitchouts and intentional balls are excluded. This leaves 3,721,545 out-of-zone pitches (`outputs/tables/pitch_table_checks.csv`). Raw data is not redistributed; follow each source's terms of use.

## Method

The full method, fixed before looking at swings after wrong calls, is in [docs/PLAN.md](docs/PLAN.md), including its amendment.

1. **Groups:** out-of-zone pitches after a called strike 1–3 inches outside the zone (wrong) or 1–3 inches inside it (correct), up to the second such call in the PA.
2. **Expected swings:** a linear model learned from the correct group only, with count, pitch location, pitch type, speed, platoon side, two-strike fouls, batter-season levels and each batter's own two-strike effect. Predictions never use the same game.
3. **Effect:** observed minus expected after wrong strikes, minus the same after correct strikes. Intervals come from 1,000 bootstrap resamples of batters.
4. **Placebo:** the same comparison on pitches before the call, which the call cannot have changed.
5. **Baseline:** one regression on both groups with the same controls.

## Results

**Wrong-call test** (`outputs/tables/wrong_call_results.csv`; 101,398 pitches after wrong strikes, 371,260 after correct ones):

| Swing rate | After wrong strike | After correct strike | Difference, points (95% CI) | p |
| --- | --- | --- | --- | --- |
| Observed | 35.81% | 35.02% | +0.79 (0.45 to 1.09) | 1.3e-6 |
| Count-adjusted | 35.79% | 35.03% | +0.76 (0.44 to 1.07) | 2.5e-6 |
| Count, batter and pitch adjusted | 36.03% | 34.96% | +1.07 (0.78 to 1.35) | 4.4e-13 (Holm 8.9e-13) |
| Baseline regression | | | +0.93 (0.64 to 1.23) | 7.0e-10 (Holm 7.0e-10) |

**Placebo, before the call** (count, batter and pitch adjusted):

| Pitches | Before wrong strike | Before correct strike | Difference, points (95% CI) | p |
| --- | --- | --- | --- | --- |
| All out-of-zone | 11.04% | 9.41% | +1.63 (1.33 to 1.91) | 5.4e-29 |
| More than 3 inches outside | 7.12% | 6.00% | +1.11 (0.84 to 1.39) | 8.5e-17 |

**Method checks:** held-out expected and actual swing rates differ by at most 0.94 points at any count (limit 1; `method_calibration.csv`). In 100 simulations the method missed a true effect of 0 or +1 point by 0.03 points or less on average (limit 0.1; `method_simulation.csv`).

**Count check** (`outputs/tables/count_swing_rates.csv`; adjusted for batter-season, pitch location, pitch type, speed and platoon side):

| Count | Out-of-zone pitches | Raw swing rate | Adjusted swing rate |
| --- | --- | --- | --- |
| 0-0 | 876,110 | 14.8% | 14.0% |
| 0-1 | 523,233 | 27.9% | 27.9% |
| 0-2 | 328,090 | 34.0% | 38.4% |
| 1-0 | 332,413 | 22.0% | 20.1% |
| 1-1 | 377,769 | 31.4% | 30.1% |
| 1-2 | 439,596 | 39.1% | 41.6% |
| 2-0 | 103,757 | 20.9% | 19.6% |
| 2-1 | 171,721 | 33.0% | 31.1% |
| 2-2 | 324,065 | 43.6% | 43.7% |
| 3-0 | 28,634 | 4.1% | 5.3% |
| 3-1 | 62,072 | 27.1% | 26.2% |
| 3-2 | 154,061 | 46.5% | 44.8% |

In each of the 11 seasons, 3-0 has the lowest adjusted rate and all four two-strike counts are above every other count.

**Batter check** (`outputs/tables/count_effect_by_control.csv`, `two_strike_gap_summary.csv`):

- Holding batter and season equal moves the count differences by at most 1.4 percentage points, so the count effect does not come from which batters reach each count.
- All 907 batters with at least 200 out-of-zone pitches both at 0-0 and with two strikes chase more with two strikes. The average gap is 27.7 points.
- The size of the gap differs by batter: 15.5 to 40.4 points from the 5th to the 95th percentile. It correlates 0.68 with the same batter's gap in the next season.

**Count balance** (`outputs/tables/count_balance.csv`): counts are distributed slightly differently after incorrect and correct calls. That alone would create a raw gap of about +0.19 points after called strikes (Test A in the table) and −0.21 after called balls (Test B, not run).

## Reproduce

Requires Python 3.12 on Windows (PowerShell).

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-windows.lock.txt
.\.venv\Scripts\python.exe -c "from pathlib import Path; import site; (Path(site.getsitepackages()[0]) / 'baseball_project.pth').write_text(str(Path.cwd() / 'src') + '\n')"
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe scripts\build_pitch_table.py --pitches <STATCAST_ROOT>
.\.venv\Scripts\python.exe scripts\count_check.py
.\.venv\Scripts\python.exe scripts\batter_check.py
.\.venv\Scripts\python.exe scripts\plot_count_check.py
.\.venv\Scripts\python.exe scripts\check_method.py
.\.venv\Scripts\python.exe scripts\run_test.py
.\.venv\Scripts\python.exe scripts\plot_wrong_call.py
```

The first script writes `data/interim/pitches_<season>.parquet`, which Git ignores. The others write tables to `outputs/tables/` and the figure to `outputs/figures/`.

## Repository layout

- `docs/`: [plan](docs/PLAN.md), [status](docs/STATUS.md) and [work log](docs/PROGRESS_LOG.md)
- `src/missed_call_chase/`: code shared by the scripts
- `scripts/`: runnable steps
- `tests/`: checks
- `data/interim/`: labelled pitch tables, rebuilt by the first script
- `data/raw/`, `data/reference/`: small inputs that are not Statcast (empty so far)
- `outputs/`: generated tables and figures

## Code map

| File | Role |
| --- | --- |
| `src/missed_call_chase/labels.py` | Zone margin, swing outcome and earlier close calls |
| `src/missed_call_chase/design.py` | Analysis sample and control variables |
| `src/missed_call_chase/model.py` | Linear probability model with batter-clustered standard errors |
| `scripts/build_pitch_table.py` | Builds one labelled pitch table per season |
| `scripts/count_check.py` | Swing rates by count and season, and count balance |
| `scripts/batter_check.py` | Whether the count effect comes from the batters |
| `scripts/plot_count_check.py` | Draws the count figure from the saved tables |
| `src/missed_call_chase/two_stage.py` | Expected swings from the correct group, count adjustment and batter bootstrap |
| `scripts/check_method.py` | Calibration and simulation checks |
| `scripts/run_test.py` | Wrong-call test, placebos and baseline regression |
| `scripts/plot_wrong_call.py` | Draws the wrong-call figure from the saved table |

## Limitations

- The placebo gap means the wrong-call and correct-call groups differ in something the model does not hold equal. The size of any effect of the call itself is not identified.
- The placebo is not a perfect zero test: its groups are defined by a call that comes later, and swing rates before the call are much lower than after it.
- The count check describes how swing rates differ by count. It does not show why, and unmeasured pitch differences may remain.
- Incorrect and correct calls differ in where the earlier pitch was, and that location may itself affect later swings.
- The Statcast `umpire` column is empty in the seasons checked (2015, 2019 and 2025), so umpires are not controlled for.

## References

TBD

## License

TBD
