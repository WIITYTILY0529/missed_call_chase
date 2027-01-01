# Missed Call Chase

Tests whether batters swing more often at out-of-zone pitches after an incorrect umpire call earlier in the same plate appearance (PA).

**Key result:** after a ball is wrongly called a strike, batters chase later pitches near that spot more. Compared with the same kind of taken pitch correctly called a ball, they swing 10.2 percentage points more often at out-of-zone pitches within 3 inches of it (95% CI 8.6 to 11.6), 7.3 points at 3–6 inches, 6.0 at 6–12 inches, and no more beyond 12 inches (`outputs/tables/distance_results.csv`).

**With a better model of expected swings** the pattern stays and most effects shrink a little: 9.3 points within 3 inches (95% CI 7.8 to 10.5) and zero beyond 12 inches. See [Revised model](#revised-model-of-expected-swings). The numbers in the rest of this section come from the first model.

![Chasing by distance from the taken pitch](outputs/figures/distance_effect.png)

By direction, the difference is 5.2 points at the same edge (95% CI 4.7 to 5.6) and −0.1 at other edges (`outputs/tables/same_take_results.csv`).

![Chasing after a wrong strike and after a correct ball](outputs/figures/same_take_effect.png)

Over all later out-of-zone pitches, batters chase 0.97 points more after a wrong strike than their own season average at the same count (95% CI 0.69 to 1.25 after bias correction; 0.33 before).

![Swing gap after a wrong strike call](outputs/figures/same_pa_effect.png)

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

The method of each stage was fixed before its own results were seen and is in [docs/PLAN.md](docs/PLAN.md). All experiments are summarised in order in [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md).

1. **Events:** out-of-zone pitches missed by more than 1 inch that the batter took, called a strike (wrong) or a ball (correct).
2. **Outcome:** whether he swings at each later out-of-zone pitch of the same PA, minus his expected swing probability at that count on a similar pitch.
3. **Comparison:** wrong strikes against correct balls, within the same edge, distance outside and position along the edge, by distance between the two pitches.
4. **Bias correction:** wrong calls only follow taken pitches, so exposed PAs over-represent days when the batter swings less. Simulated PAs with no true effect measure this bias, and it is subtracted. Results are given before and after.
5. **Uncertainty:** 1,000 bootstrap resamples of batters.

This design came after two earlier ones. The comparison with the batter's own average is kept below. The first, against correct strikes, failed its pre-call check (the groups already differed before the call) and was removed; its result is in the [log](docs/PROGRESS_LOG.md) and its two tests still count in the Holm correction (`data/reference/removed_tests.csv`).

### Expected-swing model

Expected swing = batter's level + count + batter's own two-strike response + location + pitch type + speed + handedness + extra two-strike fouls, plus a count × location correction. It is a linear regression trained on out-of-zone pitches with no wrong call so far in the PA.

Batter information enters in these places:

| Where | What it is | Specific to |
| --- | --- | --- |
| Level | His chase rate in a reference situation, pulled towards the season average when he has few pitches | batter and season |
| Two-strike response | How much more or less than average he adds with two strikes | batter, all seasons together |
| Zone edges | His average `sz_top` and `sz_bot`, which decide whether a pitch is out of the zone and by how much | batter and season |
| Batting side | Which side is inside or away, and whether the pitcher has the same hand | pitch |

The effects of count (apart from the two-strike response), location, pitch type and speed are the same for every batter. A batter's own hot zones, weakness to a pitch type and form on the day are not in the model.

### Does the expected rate match real batters?

Averaged over the pitches each batter saw in a season (2,722 batter-seasons with at least 300 out-of-zone pitches in that season and the one before; `outputs/tables/season_check_summary.csv`):

| Prediction | Correlation with the actual rate | Average miss, points |
| --- | --- | --- |
| Trained on earlier seasons only | 0.836 | 2.72 |
| Baseline: his actual rate in the season before | 0.826 | 2.86 |
| Trained on his other games that season too | 0.997 | 0.47 |

![Predicted and actual season chase rates](outputs/figures/season_check.png)

- Most of the 0.836 comes from batters chasing at similar rates from year to year: repeating last season's rate does almost as well.
- The experiments use the last version, because they compare a batter with his usual level that season. Its 0.997 is not a forecast.
- On single pitches in unseen games, the model explains 20.95% of the variance in swinging, and 24.3% with the count × location correction. Evidence for each input is in [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md#evidence-for-the-inputs-of-the-expected-swing-model).
- The batter's level was checked on its own: it repeats between random halves of a season (correlation 0.86) and adds 1.66 points of R² only when attached to the right batter. A single career level gives 95% of that gain.
- The count was checked too. Batters have their own count habits, which repeat from season to season (correlation 0.64 with two strikes), and the league's effect moves 0.5 points a year on average. It drifts, though: the gap between two-strike counts and 0-0 fell from 29.3 points in 2015 to 24.8 in 2025, while the model uses one effect for all seasons.
- The batter's own two-strike response adds 0.30 points of R², more than his own response with no strikes (0.26) or one (0.08). Separate responses at 0, 1 and 2 strikes would add 0.46; the model does not have them.
- Batters also have their own edges. They repeat from season to season (correlation 0.58 to 0.74), and adding them would gain 1.22 points of R², four times the two-strike response. The model does not have them either.
- The effect of pitch type depends on location: batters leave breaking and offspeed pitches above the zone far more often than the model expects. Letting it differ by location would gain 1.61 points of R² over one value for each of three pitch groups.
- Speed works in opposite directions by pitch group. Against the same pitcher's same pitch, 1 mph more goes with 1.61 points more chasing of breaking balls and 0.43 points less of fastballs. The model has one curve for all pitches.
- The same batter chases 1 to 2 points more against same-handed pitchers overall, but 8 to 31 points more or less on inside and away pitches depending on the pitch group. The model has one number for all pitches; letting it differ by pitch group and location would gain 1.65 points of R². See [docs/FEATURE_VERIFICATION.md](docs/FEATURE_VERIFICATION.md).
- This supports the model as a baseline. It is not evidence for the effect of a wrong call.

## Results

### Revised model of expected swings

After each input was checked on its own ([docs/FEATURE_VERIFICATION.md](docs/FEATURE_VERIFICATION.md)), the model was rebuilt and experiments 3 to 5 were run again with the same groups and metrics ([docs/PLAN.md](docs/PLAN.md), amendment 6).

- **Added:** count effect by season, the batter's own response at 0, 1 and 2 strikes and at each edge, and pitch group (fastball, breaking ball, offspeed) by location.
- **Removed:** speed, same-handedness and extra two-strike fouls.
- **Accuracy on unseen games:** R² 27.1% against 24.3%, a gain of 2.79 points (95% CI 2.68 to 2.91; `outputs/tables/revised_model/model_comparison.csv`). The largest average error at any count in any season fell from 2.06 to 0.78 points.

Extra swings after a wrong strike, in points, after bias correction (95% CI; `outputs/tables/revised_model/results.csv`):

| Test | Old model | Revised model | Revised, before bias correction |
| --- | --- | --- | --- |
| 3. Against his own count-corrected average | +0.97 (0.69 to 1.25) | +0.94 (0.66 to 1.22) | +0.24 (−0.04 to 0.50) |
| 3. Same game | +0.93 (0.64 to 1.22) | +0.95 (0.64 to 1.26) | +0.42 (0.31 to 0.87) |
| 3. Same edge minus other edges | +4.36 (3.84 to 4.88) | +3.41 (2.93 to 3.89) | +3.34 (2.85 to 3.80) |
| 4. Wrong strike minus correct ball, same edge | +5.68 (5.23 to 6.13) | +4.66 (4.23 to 5.08) | +4.19 (3.76 to 4.60) |
| 4. All later pitches | +2.44 (2.15 to 2.72) | +2.17 (1.89 to 2.44) | +1.70 (1.44 to 1.99) |
| 5. Within 3 inches | +10.6 (9.2 to 12.1) | +9.7 (8.3 to 11.2) | +9.3 (7.8 to 10.5) |
| 5. Within 3 inches minus beyond 12 | +10.2 (8.6 to 11.7) | +9.3 (7.8 to 10.8) | +9.3 (7.7 to 10.6) |

![Old and revised model](outputs/figures/revised_model/old_and_revised.png)

- All 7 tests have Holm-corrected p below 10⁻⁸ over the 16 tests run so far. That says little about the problems below, which a p-value does not measure.
- **By distance:** +9.7, +6.9, +5.5 and +0.5 points at 0–3, 3–6, 6–12 and beyond 12 inches.
- **Borderline later pitches do not explain it.** Counting only later pitches more than 1 inch outside the zone, the effect within 3 inches is +9.6 points (95% CI 7.9 to 11.2; Holm-corrected p < 10⁻²⁸ over 17 tests) against +9.7 with all of them (`strict_distance_results.csv`).
- **Against his own average, the result rests on the bias correction:** the interval before it includes zero.
- **The pre-call check still fails.** Before the wrong call, batters swing 2.0 points less than the simulation expects (95% CI 1.7 to 2.4; 2.7 with the old model).
- **By season**, the decline against his own average is flatter: +1.46 in 2015 to +0.55 in 2025, against +1.87 to +0.01 with the old model.
- **Pitcher hand**, which the model ignores: 40.5% of pitches after wrong calls come from same-handed pitchers, against 45.6% of the others. Multiplied by the measured gaps by hand, this could shift the tests by −0.1 to +0.3 points (`hand_mix.csv`, `hand_shift.csv`).

### By distance from the taken pitch

As in the next section, but split by the distance at the plate between the taken pitch and the later pitch. Position along the edge is also held equal (`outputs/tables/distance_results.csv`, bias in `distance_bias.csv`).

| Distance | Pitches after wrong strike | After wrong strike | After correct ball | Difference (95% CI) | Bias-corrected (95% CI) | Same edge only |
| --- | --- | --- | --- | --- | --- | --- |
| **0–3 in (main)** | 5,389 | +6.95 | −3.26 | **+10.21 (8.65 to 11.59)** | +10.64 (9.15 to 12.13) | +10.11 |
| 3–6 in | 10,296 | +5.00 | −2.28 | +7.28 (6.15 to 8.29) | +7.78 (6.71 to 8.85) | +7.56 |
| 6–12 in | 24,741 | +3.51 | −2.45 | +5.96 (5.29 to 6.67) | +6.45 (5.75 to 7.14) | +5.94 |
| Over 12 in | 89,724 | −0.38 | −0.36 | −0.01 (−0.35 to 0.32) | +0.48 (0.14 to 0.81) | +2.96 |

Two tests, Holm-corrected over all 9 so far: within 3 inches, p = 9.2e-44; within 3 minus beyond 12 inches, +10.22 points (8.63 to 11.62), p = 7.6e-38. The other rows are not tested.

- **Spot and direction both matter:** at the same edge the difference shrinks with distance but is still +2.96 points beyond 12 inches.
- **Without a model:** exact matching gives +9.71, +9.08, +6.24 and −0.09 points for the four bands (`experiments/scratch/matched_distance.py`; about two thirds of the pitches have a match).
- **Check:** in simulations the corrected method recovered a +1 point effect with an error of 0.04 points or less in both tests (limit 0.2).

### Wrong strike against correct ball, after the same taken pitch

Both groups took a pitch more than 1 inch outside. They are compared within the same edge and distance band of that pitch, with count, batter and the current pitch held equal (`outputs/tables/same_take_results.csv`, bias in `same_take_bias.csv`).

| Later pitches | After wrong strike | After correct ball | Difference (95% CI) | Bias-corrected (95% CI) | Holm p |
| --- | --- | --- | --- | --- | --- |
| **Same edge (main)** | +3.57 | −1.62 | **+5.19 (4.73 to 5.62)** | +5.68 (5.23 to 6.13) | 3.1e-133 |
| Other edges | −0.47 | −0.34 | −0.13 (−0.47 to 0.22) | +0.33 (−0.02 to 0.69) | not tested |
| All | +1.16 | −0.81 | +1.97 (1.69 to 2.26) | +2.44 (2.15 to 2.72) | 8.2e-63 |

Values are points above or below the batter's expected swing rate. There are 52,514 same-edge pitches after wrong strikes; a pitch can follow more than one taken pitch. Holm correction covers the 7 tests run up to that point.

- **By season:** the same-edge difference is positive in all 11 seasons, from +3.4 to +5.7 points, with every interval above zero.
- **Without a model:** matching exactly on count, taken pitch and current pitch gives 39.1% against 33.4%, +5.74 points at the same edge and −0.07 at others (`experiments/scratch/matched_check.py`; 68% of the pitches after wrong strikes have a match, because 0-1 and 0-2 cannot follow a ball).
- **Checks:** the first simulation check failed, so a bias correction was added before any real result was seen. The corrected method recovered a +1 point effect with an error of 0.09 points (limit 0.1).

### Same plate appearance, against the batter's own average

130,150 exposed pitches (`outputs/tables/same_pa_results.csv`; bias from `same_pa_bias.csv`). Batters swung at 36.2% of them, against an expected 35.8%.

| Comparison, points | Before correction (95% CI) | After correction (95% CI) | Holm p |
| --- | --- | --- | --- |
| **Main: own average at the same count** | +0.33 (0.06 to 0.60) | **+0.97 (0.69 to 1.25)** | 3.2e-11 |
| Secondary: main, against the same game | +0.52 | +0.93 (0.64 to 1.22) | 7.1e-10 |
| Secondary: same edge as the wrong call minus other edges | +3.92 (3.38 to 4.46) | +4.36 (3.84 to 4.88) | 3.7e-60 |
| Reference: count and pitch held equal | +1.04 (0.80 to 1.28) | +1.66 (1.40 to 1.91) | not tested |

P-values are for the corrected estimates, Holm-corrected over the 5 tests run up to that point, including the two of the removed experiment. With day-to-day variation 20% lower or higher, the main result is +0.79 or +1.19. No percentile interval is given for the uncorrected same-game estimate, because its bootstrap distribution is not centred on the estimate.

- **Edge result rechecked:** letting the count effect differ by location changes the same-edge average from +3.39 to +3.56 and other edges from −0.53 to −0.47 (`same_pa_edge_recheck.csv`).
- **By season (main, corrected):** from +1.87 in 2015 to +0.01 in 2025; positive in all 11, with the interval above zero in 2015–2018 and 2021.
- **Pre-call check:** pitches thrown before the wrong call cannot be affected by it, so they show what the method gets wrong. On them, batters chased 2.66 points *less* than the zero-effect simulation predicts (0.79 less with pitch held equal). The simulation therefore misses some of the selection.
- **Checks:** largest held-out gap by count 0.17 points; a true +1 point effect was recovered as +0.92.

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
.\.venv\Scripts\python.exe scripts\check_same_pa.py
.\.venv\Scripts\python.exe scripts\run_same_pa.py
.\.venv\Scripts\python.exe scripts\plot_same_pa.py
.\.venv\Scripts\python.exe scripts\check_same_take.py
.\.venv\Scripts\python.exe scripts\run_same_take.py
.\.venv\Scripts\python.exe scripts\plot_same_take.py
.\.venv\Scripts\python.exe scripts\check_distance.py
.\.venv\Scripts\python.exe scripts\run_distance.py
.\.venv\Scripts\python.exe scripts\plot_distance.py
.\.venv\Scripts\python.exe scripts\feature_evidence.py
.\.venv\Scripts\python.exe scripts\plot_feature_evidence.py
.\.venv\Scripts\python.exe scripts\season_check.py
.\.venv\Scripts\python.exe scripts\plot_season_check.py
.\.venv\Scripts\python.exe scripts\revised_model\compare_models.py
.\.venv\Scripts\python.exe scripts\revised_model\simulate.py
.\.venv\Scripts\python.exe scripts\revised_model\run.py
.\.venv\Scripts\python.exe scripts\revised_model\strict_distance.py
.\.venv\Scripts\python.exe scripts\revised_model\hand_mix.py
.\.venv\Scripts\python.exe scripts\revised_model\plot.py
.\.venv\Scripts\python.exe scripts\feature_verification\01_batter_level.py
.\.venv\Scripts\python.exe scripts\feature_verification\01_batter_level_plot.py
.\.venv\Scripts\python.exe scripts\feature_verification\02_count_batter.py
.\.venv\Scripts\python.exe scripts\feature_verification\02_count_league.py
.\.venv\Scripts\python.exe scripts\feature_verification\02_count_plot.py
.\.venv\Scripts\python.exe scripts\feature_verification\03_two_strike_response.py
.\.venv\Scripts\python.exe scripts\feature_verification\03_two_strike_response_plot.py
.\.venv\Scripts\python.exe scripts\feature_verification\04_location_batter.py
.\.venv\Scripts\python.exe scripts\feature_verification\04_location_league.py
.\.venv\Scripts\python.exe scripts\feature_verification\04_location_form.py
.\.venv\Scripts\python.exe scripts\feature_verification\04_location_plot.py
.\.venv\Scripts\python.exe scripts\feature_verification\04_location_values_plot.py
.\.venv\Scripts\python.exe scripts\feature_verification\05_pitch_type_batter.py
.\.venv\Scripts\python.exe scripts\feature_verification\05_pitch_type_league.py
.\.venv\Scripts\python.exe scripts\feature_verification\05_pitch_type_form.py
.\.venv\Scripts\python.exe scripts\feature_verification\05_pitch_type_plot.py
.\.venv\Scripts\python.exe scripts\feature_verification\06_speed.py --pitches <STATCAST_ROOT>
.\.venv\Scripts\python.exe scripts\feature_verification\06_speed_plot.py
.\.venv\Scripts\python.exe scripts\feature_verification\07_same_hand_league.py --pitches <STATCAST_ROOT>
.\.venv\Scripts\python.exe scripts\feature_verification\07_same_hand_batter.py --pitches <STATCAST_ROOT>
.\.venv\Scripts\python.exe scripts\feature_verification\07_same_hand_plot.py
```

The first script writes `data/interim/pitches_<season>.parquet`, which Git ignores. The others write tables to `outputs/tables/` and the figure to `outputs/figures/`.

## Repository layout

- `docs/`: [experiment summary](docs/EXPERIMENTS.md), [feature verification](docs/FEATURE_VERIFICATION.md), [plan](docs/PLAN.md), [status](docs/STATUS.md) and [work log](docs/PROGRESS_LOG.md)
- `src/missed_call_chase/`: code shared by the scripts
- `scripts/`: runnable steps
- `tests/`: checks
- `data/interim/`: labelled pitch tables, rebuilt by the first script
- `data/raw/`, `data/reference/`: small inputs that are not Statcast (p-values of removed tests)
- `outputs/`: generated tables and figures; checks of single model inputs are in `figures/feature_verification/` and `tables/feature_verification/`, one numbered folder per input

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
| `src/missed_call_chase/same_pa.py` | Exposure within the PA and the three comparisons |
| `scripts/check_same_pa.py` | Calibration, simulated PAs and the bias table |
| `scripts/run_same_pa.py` | Same-PA test and pre-call check |
| `scripts/plot_same_pa.py` | Draws the same-PA figure |
| `src/missed_call_chase/same_take.py` | Events and the wrong-strike against correct-ball contrast |
| `scripts/check_same_take.py` | Simulation check and bias for that contrast |
| `scripts/run_same_take.py` | Wrong strike against correct ball |
| `scripts/plot_same_take.py` | Draws its figure |
| `src/missed_call_chase/distance.py` | Distance bands, position along the edge and the contrast by distance |
| `scripts/check_distance.py` | Simulation check and bias by distance |
| `scripts/run_distance.py` | Extra chasing by distance |
| `scripts/plot_distance.py` | Draws its figure |
| `scripts/feature_evidence.py` | Evidence for each input of the expected-swing model |
| `scripts/plot_feature_evidence.py` | Draws its figure |
| `scripts/season_check.py` | Predicted against actual season chase rates |
| `scripts/plot_season_check.py` | Draws its figure |
| `src/missed_call_chase/revised.py` | Revised model of expected swings |
| `scripts/revised_model/compare_models.py` | Old against revised model on unseen games |
| `scripts/revised_model/simulate.py` | Bias of experiments 3 to 5 with the revised model, and its check |
| `scripts/revised_model/run.py` | Experiments 3 to 5 with the revised model |
| `scripts/revised_model/strict_distance.py` | Experiment 5 without later pitches within 1 inch of the zone, with its bias check |
| `scripts/revised_model/hand_mix.py` | Mix of pitcher hands after wrong calls and elsewhere |
| `scripts/revised_model/plot.py` | Draws old and revised results |
| `scripts/feature_verification/01_batter_level.py` | Checks of the batter's level: split half, shuffled labels, level models |
| `scripts/feature_verification/01_batter_level_plot.py` | Draws their figures |
| `scripts/feature_verification/02_count_batter.py` | Checks of batters' own count habits |
| `scripts/feature_verification/02_count_league.py` | Checks of the league's count effect by season |
| `scripts/feature_verification/02_count_plot.py` | Draws their figures |
| `scripts/feature_verification/03_two_strike_response.py` | Batters' own response by group of counts |
| `scripts/feature_verification/03_two_strike_response_plot.py` | Draws its figure |
| `scripts/feature_verification/04_location_batter.py` | Checks of batters' own location habits |
| `scripts/feature_verification/04_location_league.py` | Checks of the league's location values by season |
| `scripts/feature_verification/04_location_form.py` | Checks of finer location groups |
| `scripts/feature_verification/04_location_plot.py`, `04_location_values_plot.py` | Draw their figures |
| `scripts/feature_verification/pitch_groups.py` | The three pitch groups: fastball, breaking ball, offspeed |
| `scripts/feature_verification/05_pitch_type_batter.py` | Checks of batters' own pitch-type habits |
| `scripts/feature_verification/05_pitch_type_league.py` | League values by season, and the split into count, type and location |
| `scripts/feature_verification/05_pitch_type_form.py` | Checks of finer pitch-type effects |
| `scripts/feature_verification/05_pitch_type_plot.py` | Draws their figures |
| `scripts/feature_verification/06_speed.py` | Effect of 1 mph with more and more held equal; `--simulate` checks the method |
| `scripts/feature_verification/06_speed_plot.py` | Draws its figure |
| `scripts/feature_verification/07_same_hand_league.py` | Same batter against each pitcher hand, league average |
| `scripts/feature_verification/07_same_hand_batter.py` | Batters' own gaps and gains in accuracy; `--simulate` checks the method |
| `scripts/feature_verification/07_same_hand_plot.py` | Swing rates by batter and pitcher hand, and the figure |
| `src/missed_call_chase/two_stage.py` | Expected swings from the comparison pitches and batter bootstrap |

## Limitations

- The revised model was designed after the earlier results, on the same seasons. It is a recheck, not independent confirmation.
- About two thirds of the result against the batter's own average comes from the bias correction, which rests on a simulation that does not reproduce how batters swung before the wrong call.
- Wrong and correct calls are not assigned at random. An umpire with a wide zone at one edge produces more wrong calls there, and a batter who already knows that may chase there regardless of this call. The umpire is not in the data.
- The expected swing rate is only partly batter-specific. A batter's level, two-strike response, zone height and batting side are his own, but the effects of count (apart from the two-strike response), location, pitch type, speed, same-handedness and extra fouls are the same for every batter. A batter who chases low pitches or sliders unusually often is therefore misjudged on them. Batters do have such habits by edge (see [feature verification](docs/FEATURE_VERIFICATION.md#04-location)). Whether they affect the results was not checked; they matter most for the comparisons by edge and distance.
- The pre-call check is not expected to give exactly zero: its groups are defined by a call that comes later, and swing rates before the call are much lower than after it.
- The model uses one league count effect for 2015–2025, but the effect drifts. Part of the decline by season in the comparison with the batter's own average could come from this; the decline is flatter in the revised model, which has one effect per season, but other inputs changed too.
- The count check describes how swing rates differ by count. It does not show why, and unmeasured pitch differences may remain.
- The Statcast `umpire` column is empty in the seasons checked (2015, 2019 and 2025), so umpires are not controlled for.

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
