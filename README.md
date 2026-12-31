# Missed Call Chase

Tests whether batters swing more often at out-of-zone pitches after an incorrect umpire call earlier in the same plate appearance (PA).

**Key result:** TBD. Whether an incorrect call changes later swings has not been tested yet.

**First check, done:** count changes how often batters chase. With batter, season and pitch held equal, they swing at 14.0% of out-of-zone pitches at 0-0 and 38.4–44.8% with two strikes (`outputs/tables/count_swing_rates.csv`). Tests A and B therefore need to control for count.

![Swing rate on out-of-zone pitches by count, season and batter](outputs/figures/count_check.png)

## Research question

With count, pitch and batter held equal, does an earlier incorrect call change the chance that the batter swings at a later out-of-zone pitch in the same PA?

## Data

| Input | Source | Location |
| --- | --- | --- |
| Statcast pitch-by-pitch Parquet | Baseball Savant | not included; the archive layout is `YYYY/MM/statcast_YYYY_MM.parquet` |

Scope: regular seasons 2015–2025, batters with at least 100 pitches in the season. Bunts, pitchouts and intentional balls are excluded. This leaves 3,721,545 out-of-zone pitches (`outputs/tables/pitch_table_checks.csv`). Raw data is not redistributed; follow each source's terms of use.

## Method

Step 1 is done; steps 2 and 3 have not been run. The full plan, fixed before looking at any result, is in [docs/PLAN.md](docs/PLAN.md).

1. **Count check:** swing rate on out-of-zone pitches at each of the 12 counts, raw and adjusted, and whether the counts are balanced between the comparison groups.
2. **Test A:** later out-of-zone pitches after a called strike 1–3 inches outside the zone, against those after a called strike 1–3 inches inside it.
3. **Test B:** later out-of-zone pitches after a called ball 1–3 inches inside the zone, against those after a called ball 1–3 inches outside it.

Tests A and B use a linear probability model of swinging, with batter-season effects and controls for count, pitch location, pitch type, speed, platoon side and pitch number.

## Results

**Tests A and B:** not run.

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

**Count balance** (`outputs/tables/count_balance.csv`): counts are distributed slightly differently after incorrect and correct calls. That alone would create a raw gap of about +0.21 points in Test A and −0.17 in Test B.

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
| `scripts/plot_count_check.py` | Draws the figure from the saved tables |

## Limitations

- The count check describes how swing rates differ by count. It does not show why, and unmeasured pitch differences may remain.
- Incorrect and correct calls differ in where the earlier pitch was, and that location may itself affect later swings.
- The Statcast `umpire` column is empty in the seasons checked (2015, 2019 and 2025), so umpires are not controlled for.

## References

TBD

## License

TBD
