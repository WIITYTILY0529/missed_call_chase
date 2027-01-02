# Missed Call Chase

Tests whether batters swing more often at out-of-zone pitches after an umpire wrongly calls a ball a strike earlier in the same plate appearance (PA).

**Key result:** after a wrong strike, batters chase later pitches near that spot more. Compared with the same kind of taken pitch correctly called a ball, they swing 9.7 percentage points more often at out-of-zone pitches within 3 inches of it (95% CI 8.3 to 11.2), 6.9 points at 3–6 inches, 5.5 at 6–12 inches and 0.5 beyond 12 inches (`outputs/tables/results.csv`). Leaving out borderline later pitches does not change this: 9.6 points within 3 inches.

Over the whole rest of the PA the effect is small and less certain: 0.9 points above the batter's own average at the same count, and only after a bias correction ([Limitations](#limitations)).

![The experiments and their results](outputs/figures/experiments.png)

## Research question

With count, pitch and batter held equal, does an earlier incorrect call change the chance that the batter swings at a later out-of-zone pitch in the same PA?

## Data

| Input | Source | Location |
| --- | --- | --- |
| Statcast pitch-by-pitch Parquet | Baseball Savant | not included; the archive layout is `YYYY/MM/statcast_YYYY_MM.parquet` |

Scope: regular seasons 2015–2025, batters with at least 100 pitches in the season. Bunts, pitchouts and intentional balls are excluded. This leaves 3,721,545 out-of-zone pitches (`outputs/tables/pitch_table_checks.csv`). Raw data is not redistributed; follow each source's terms of use.

## Method

The method of each stage was fixed before its own results were seen and is in [docs/PLAN.md](docs/PLAN.md). All experiments are in [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md).

1. **Wrong call:** a pitch more than 1 inch outside the zone that the batter took and the umpire called a strike. The same kind of pitch called a ball is the comparison.
2. **Outcome:** for each later out-of-zone pitch of the same PA, swing (1 or 0) minus xSwing. Later pitches inside the zone are never counted.
3. **Experiment 3:** pitches after a wrong strike against the batter's own average at that count, against other pitches in the same game, and at the same edge as the call against other edges.
4. **Experiment 4:** pitches after a wrong strike against pitches after a correct ball, where the taken pitch had the same edge and distance outside.
5. **Experiment 5:** as experiment 4, with position along the edge also equal, by distance between the taken and the later pitch. It is repeated with only later pitches more than 1 inch outside.
6. **Bias correction:** a wrong call needs a taken pitch, so these PAs over-represent days when the batter swings less. Simulated PAs with no true effect measure this bias, and it is subtracted.
7. **Uncertainty:** 1,000 bootstrap resamples of batters. P-values are Holm-corrected over all 19 tests run in the project, including those of earlier designs (`data/reference/earlier_tests.csv`).

### xSwing, the expected-swing model

![The xSwing model](outputs/figures/xswing_model.png)

xSwing is the chance that this batter swings at this out-of-zone pitch when no wrong call came before it in the PA. It is a sum of six parts:

| Part | What it is | Specific to |
| --- | --- | --- |
| Batter's level | His usual chase rate, pulled towards the season average when he has few pitches | batter and season |
| Count | One value for each of the 12 counts | league, by season |
| Location | 180 regions: 4 edges × 9 distances × 5 positions along the edge, corrected for count | league |
| Pitch group × location | Fastball, breaking ball, offspeed or other, in 36 regions | league |
| Strike response | How much more or less than average he swings at 0, 1 and 2 strikes | batter, all seasons |
| Edge response | The same for inside, away, high and low pitches | batter, all seasons |

His average `sz_top` and `sz_bot` also decide which pitches are out of the zone, and his batting side which are inside or away.

- **Fitting:** least squares on 3,473,195 out-of-zone pitches with no earlier wrong call. Each game is predicted without using that game.
- **Inputs:** each was checked on its own ([docs/FEATURE_VERIFICATION.md](docs/FEATURE_VERIFICATION.md)). Speed, the pitcher's hand and extra two-strike fouls were left out.

Accuracy on games the model did not see (`outputs/tables/xswing_accuracy.csv`):

| Measure | Value |
| --- | --- |
| Variation in single swings explained (R²) | 27.1% (95% CI 26.8 to 27.3) |
| The same for the averages of 1% groups of xSwing, weighted by pitches | 98.3% |
| Mean squared error, the measure used to compare models | 0.1469 |
| Largest average error at any count | 0.3 points |
| Largest average error at any count in any season | 0.8 points |
| Correlation with a batter's actual season chase rate (4,062 batter-seasons with 300+ pitches) | 0.98 |

The 98.3% shows that xSwing is right on average, not that it can predict single swings: a single pitch is always 1 or 0, so even an exact probability misses it. The 0.98 is not a forecast: his other games of that season set his level. ![Actual swing rate at every 1% of xSwing](outputs/figures/xswing_calibration.png)

Because the model is a straight sum, it misses in a pattern: between 0% and 90% the actual rate is up to 3.9 points away from xSwing, and 9% of pitches get an xSwing below 0%, where batters swung 1.2% of the time (`outputs/tables/xswing_calibration_1pt.csv`).

Every pitch, with the line fitted to them:

![All pitches and the regression line](outputs/figures/xswing_all_pitches.png)

## Results

Extra swings after a wrong strike, in points (95% CI; `outputs/tables/results.csv`, bias in `bias.csv`):

| Comparison | Before bias correction | After bias correction |
| --- | --- | --- |
| **3. Own average at the same count** | +0.2 (−0.0 to 0.5) | **+0.9 (0.7 to 1.2)** |
| 3. Same game | +0.4 (0.3 to 0.9) | +1.0 (0.6 to 1.3) |
| 3. Same edge minus other edges | +3.3 (2.9 to 3.8) | +3.4 (2.9 to 3.9) |
| **4. Wrong strike minus correct ball, same edge** | +4.2 (3.8 to 4.6) | **+4.7 (4.2 to 5.1)** |
| 4. Other edges (not tested) | +0.1 (−0.3 to 0.4) | +0.5 (0.2 to 0.9) |
| 4. All later pitches | +1.7 (1.4 to 2.0) | +2.2 (1.9 to 2.4) |

By distance between the taken and the later pitch, after bias correction:

| Distance | Pitches after a wrong strike | 5. All out-of-zone pitches | 5. Only more than 1 inch outside |
| --- | --- | --- | --- |
| **0–3 inches** | 5,389 | **+9.7 (8.3 to 11.2)** | **+9.6 (7.9 to 11.2)** |
| 3–6 inches (not tested) | 10,296 | +6.9 (5.9 to 8.0) | +7.6 (6.4 to 8.7) |
| 6–12 inches (not tested) | 24,741 | +5.5 (4.9 to 6.2) | +5.0 (4.3 to 5.7) |
| Over 12 inches (not tested) | 89,724 | +0.5 (0.1 to 0.8) | +0.5 (0.2 to 0.8) |
| 0–3 minus over 12 inches | | +9.3 (7.8 to 10.8) | +9.0 (7.4 to 10.7), not tested |

- All 8 tests above have Holm-corrected p below 10⁻⁸ (`scripts/holm.py`). That does not cover the problems under [Limitations](#limitations).
- **Borderline pitches** do not explain the result. A later pitch just outside may look like a strike, but the effect stays when only pitches more than 1 inch outside are counted.
- **The pre-call check fails.** On pitches before the wrong call, which it cannot have affected, batters swing 2.0 points less than the simulation expects (95% CI 1.7 to 2.4).
- **Simulation check:** a built-in effect of 1 point was recovered with an error under 0.2 points in every test (`bias_simulation.csv`).

### How far outside the wrong strike was

![Extra swings by how far outside the zone the wrong strike was](outputs/figures/first_pitch_distance.png)

Experiments 4 and 5 again, with the first pitches split by how far outside the zone they were (`outputs/tables/first_pitch_distance.csv`). Points after bias correction, 95% CI:

| First pitch outside by | All later out-of-zone pitches | Later out-of-zone pitches within 3 inches of the first |
| --- | --- | --- |
| 1–1.5 inches | +2.1 (1.5 to 2.6) | +6.3 (3.1 to 9.4) |
| 1.5–2 inches | +2.1 (1.5 to 2.6) | +12.3 (9.1 to 15.6) |
| 2–2.5 inches | +1.9 (1.3 to 2.5) | +8.1 (4.9 to 11.2) |
| 2.5–3 inches | +2.4 (1.6 to 3.1) | +9.0 (5.3 to 12.7) |
| 3–4 inches | +2.4 (1.7 to 3.1) | +11.2 (7.3 to 15.1) |
| Over 4 inches | +4.0 (2.9 to 5.2) | +15.8 (10.6 to 21.1) |
| **Trend per inch** | **+0.39 (0.11 to 0.66)**, p = 0.006, Holm 0.011 | **+1.83 (0.32 to 3.34)**, p = 0.017, Holm 0.017 |

- The increase is not steady. Over all later pitches the first five groups lie between +1.9 and +2.4, and the rise comes mostly from first pitches over 4 inches outside.
- That last group is small: 6,555 later pitches after a wrong strike, 270 of them within 3 inches.
- The split was designed after the main results were seen. Its bias comes from 6 simulated sets of seasons at one setting of day-to-day variation, not the 30 runs used for the main tests.

### Count and batter checks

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
.\.venv\Scripts\python.exe scripts\model_accuracy.py
.\.venv\Scripts\python.exe scripts\plot_xswing.py
.\.venv\Scripts\python.exe scripts\plot_calibration.py
.\.venv\Scripts\python.exe scripts\plot_all_pitches.py
.\.venv\Scripts\python.exe scripts\simulate_bias.py
.\.venv\Scripts\python.exe scripts\run_experiments.py
.\.venv\Scripts\python.exe scripts\first_pitch_distance.py
.\.venv\Scripts\python.exe scripts\holm.py
.\.venv\Scripts\python.exe scripts\plot_first_pitch_distance.py
.\.venv\Scripts\python.exe scripts\hand_mix.py
.\.venv\Scripts\python.exe scripts\plot_experiments.py
```

The first script writes `data/interim/pitches_<season>.parquet`, which Git ignores. The others write to `outputs/tables/` and `outputs/figures/`.

## Repository layout

- `docs/`: [experiments](docs/EXPERIMENTS.md), [feature verification](docs/FEATURE_VERIFICATION.md), [plan](docs/PLAN.md), [status](docs/STATUS.md) and [work log](docs/PROGRESS_LOG.md)
- `src/missed_call_chase/`: code shared by the scripts
- `scripts/`: runnable steps
- `tests/`: checks
- `data/interim/`: labelled pitch tables, rebuilt by the first script
- `data/reference/`: p-values of tests run with earlier designs
- `outputs/`: tables and figures; checks of single model inputs are in the `feature_verification/` folders

## Code map

| File | Role |
| --- | --- |
| `src/missed_call_chase/xswing.py` | The xSwing model, and the batter's own average corrected for count |
| `src/missed_call_chase/pitches.py` | Pitch codes, and which pitches follow a wrong call |
| `src/missed_call_chase/comparisons.py` | Wrong strike against correct ball, by edge and by distance |
| `src/missed_call_chase/labels.py` | Zone margin, swing outcome and earlier close calls |
| `src/missed_call_chase/design.py` | Analysis sample and control variables of the count check |
| `src/missed_call_chase/model.py` | Linear probability model of the count check |
| `scripts/build_pitch_table.py` | Builds one labelled pitch table per season |
| `scripts/count_check.py`, `batter_check.py`, `plot_count_check.py` | Experiment 1: count and batter checks |
| `scripts/model_accuracy.py`, `plot_xswing.py` | Accuracy of xSwing, worked example and its image |
| `scripts/plot_calibration.py`, `plot_all_pitches.py` | xSwing against actual swings: by 1% of xSwing, and every pitch |
| `scripts/simulate_bias.py` | Bias of experiments 3 to 5 from simulated seasons, and its check |
| `scripts/run_experiments.py` | Experiments 3 to 5 |
| `scripts/first_pitch_distance.py`, `plot_first_pitch_distance.py` | Extra swings by how far outside the first pitch was, and its plot |
| `scripts/holm.py` | Holm correction over all tests of the project |
| `scripts/hand_mix.py` | How far the pitcher's hand could shift the results |
| `scripts/plot_experiments.py` | Image of the experiments and results |

## Limitations

- **Not independent confirmation.** The model and the experiments were refined on the same seasons they are tested on.
- **The result against the batter's own average rests on the bias correction.** Before it, the interval includes zero. The correction comes from a simulation that does not reproduce how batters swung before the wrong call (the failed pre-call check); the cause is unknown.
- **Umpires are not controlled for.** Wrong calls are not assigned at random. An umpire with a wide zone at one edge makes more wrong calls there, and a batter who already knows that may chase there regardless of this call. The Statcast `umpire` column is empty in the seasons checked (2015, 2019 and 2025).
- **xSwing is only partly batter-specific.** The effects of count, location and pitch group are the same for every batter, apart from his own responses by strikes and by edge. A batter who chases sliders unusually often is misjudged on them.
- **The pitcher's hand is not in the model.** Same-handed pitchers threw 40.5% of the pitches after wrong calls and 45.6% of the others. From the measured gaps by hand, this could shift experiments 4 and 5 and the same-edge comparison by −0.1 to +0.3 points (`hand_shift.csv`).
- **The zone is measured with error.** Some pitches labelled just outside may have touched it.
- The count check describes how swing rates differ by count, not why.

## References

Data

- MLB Advanced Media, Baseball Savant. [Statcast Search CSV Documentation](https://baseballsavant.mlb.com/csv-docs). Definitions of `sz_top`, `sz_bot`, `plate_x`, `plate_z` and `description`.

Methods

- Efron, B., and Morris, C. (1975). Data Analysis Using Stein's Estimator and Its Generalizations. *Journal of the American Statistical Association*, 70(350), 311–319. The idea of pulling a batter's estimate towards the average when he has little data, shown on batting averages.
- Cameron, A. C., Gelbach, J. B., and Miller, D. L. (2008). [Bootstrap-Based Improvements for Inference with Clustered Errors](https://doi.org/10.1162/rest.90.3.414). *Review of Economics and Statistics*, 90(3), 414–427. Background for resampling whole batters; this project uses a simpler version than the ones they recommend for few clusters.
- Holm, S. (1979). A Simple Sequentially Rejective Multiple Test Procedure. *Scandinavian Journal of Statistics*, 6(2), 65–70. The multiple-testing correction.

Related work

- Yee, R., and Deshpande, S. K. (2023). [Evaluating plate discipline in Major League Baseball with Bayesian Additive Regression Trees](https://arxiv.org/abs/2305.05752). arXiv:2305.05752. Models batters' swing decisions by pitch and count, but not their reaction to earlier calls.

## License

The code in this repository is released under the [MIT License](LICENSE). Statcast data remains subject to the terms of its original source.
