# Experiment summary

**Finding:** after a ball is wrongly called a strike, batters chase later pitches near that spot more. Against the same kind of taken pitch correctly called a ball, the difference is 10.2 points within 3 inches and zero beyond 12 inches.

**Hypothesis (the user's):** the batter tries to cover the area of the wrong call and so swings at more out-of-zone pitches in the rest of the plate appearance (PA).

Data: MLB regular seasons 2015–2025, 3,721,545 out-of-zone pitches. "Swing" means any swing (whiff, foul, foul tip, in play). "Points" are percentage points. Full tables are in the [README](../README.md#results), and the method of each stage, fixed before its own results were seen, is in [PLAN.md](PLAN.md).

## Common setup

- **Zone:** 17-inch plate and the batter's season-average top and bottom, plus the 1.45-inch ball radius.
- **Expected swing:** linear regression on count, batter-season, the batter's own two-strike response, pitch location, type, speed, handedness and two-strike fouls. Predictions never use the same game.
- **Uncertainty:** 1,000 bootstrap resamples of batters. P-values are Holm-corrected over all tests run so far (9 for experiments 1–5, 16 with the revised model, 17 with the stricter experiment 5).
- **Bias correction (experiments 3–5):** a wrong call needs a taken pitch, which happens more on days when the batter swings less. PAs simulated with no effect measure the resulting bias.

## 1. Does count change chasing?

- **Question:** must later comparisons hold count equal?
- **Result:** yes. The adjusted swing rate is 14.0% at 0-0, 5.3% at 3-0 and 38.4–44.8% with two strikes. All 907 batters with enough pitches chase more with two strikes than at 0-0.
- **Source:** `count_swing_rates.csv`, `two_strike_gap_summary.csv`

## Evidence for the inputs of the expected-swing model

![Evidence for each input](../outputs/figures/feature_evidence.png)

Measured on 3,473,195 comparison pitches. "Accuracy lost" is the drop in R² on games the model did not see when the input is removed; the full model has 20.95%. The 95% intervals of all rows exclude zero.

| Input | Accuracy lost, points of R² | Effect with the other inputs held equal |
| --- | --- | --- |
| Location | 13.15 | inside: 56.9% at 0–1 inch outside, 21.3% at 6–9 inches |
| Count | 4.66 | 5.7% at 3-0 to 43.9% at 3-2 |
| Batter (level and two-strike response) | 1.94 | middle 90% of batter-seasons: −8.9 to +10.2 points; next-season correlation 0.85 |
| Pitch type | 0.61 | 20.8% four-seam to 36.7% splitter |
| Batter's two-strike response alone | 0.31 | middle 90% of batters: −8.7 to +8.9 points |
| Speed | 0.02 | +1.0 points from the 85.5 to the 94.5 mph bin; +4.0 from 76.5 to 82.5 (the fitted curve gives +2.1 from 85 to 95, so it does not follow speed exactly) |
| Extra two-strike fouls | 0.01 | +1.5, +3.1 and +4.8 points for 1, 2 and 3 or more |
| Same hand | 0.01 | +1.2 points |
| Count × location correction (added in experiments 4 and 5) | 3.33 gained | raises R² to 24.3% |

- Speed, extra fouls and handedness are related to swinging but add almost nothing to accuracy.
- Closer checks of single inputs, starting with the batter's level, are in [FEATURE_VERIFICATION.md](FEATURE_VERIFICATION.md).
- These are associations, not causes. For example, batters who foul off many pitches may already be swinging more that day.
- **Source:** `scripts/feature_evidence.py`, `feature_importance.csv`, `feature_effects.csv`, `feature_batters.csv`

## Predicted against actual season chase rates

![Predicted and actual season chase rates](../outputs/figures/season_check.png)

Each batter's season rate is the average of the model's expected swings over the out-of-zone pitches he actually saw. The sample is 2,722 batter-seasons with at least 300 such pitches in that season and the one before. Pitches after a wrong call are left out.

| Prediction | Correlation | Average miss, points | RMSE, points |
| --- | --- | --- | --- |
| Next season: trained on earlier seasons only | 0.836 | 2.72 | 3.43 |
| Baseline: his actual rate in the season before | 0.826 | 2.86 | 3.59 |
| Baseline: the same model with an average batter's level | −0.072 | 5.07 | 6.37 |
| Same season: his other games that season are in the training data | 0.997 | 0.47 | 0.62 |

- The same-season row is not a forecast. About 80% of his own season sets his level, so it shows that the model reproduces a batter's average, not that it can predict one.
- Chance alone would give an RMSE of about 1.5 points, so most of the next-season miss is something the model does not know, such as a batter changing his approach.
- Knowing the pitches he will see improves little on repeating his last rate.
- The forecast uses the real pitches and counts of the target season, which would not be known in advance.
- **Source:** `scripts/season_check.py`, `season_check.csv`, `season_check_summary.csv`

Experiment 2 (wrong against correct strikes) was removed at the user's request. Its result is in the [log](PROGRESS_LOG.md), and its two tests still count in the Holm correction.

## 3. Against the batter's own average

- **Comparison:** pitches after a called strike more than 1 inch outside, in the same PA, against the batter's season average at the same count.
- **Result:** +0.33 points (0.06 to 0.60) before and +0.97 (0.69 to 1.25) after bias correction. With similar pitches held equal, the increase was at the edge of the wrong call (+3.39) and not at other edges (−0.53).
- **Weakness:** swings before the wrong call did not match the simulation, so the size is uncertain.
- **Source:** `same_pa_results.csv`

## 4. Wrong strike against correct ball

- **Question:** does the increase come from the call, or from having just seen a pitch there?
- **Comparison:** both groups took a pitch more than 1 inch outside, at the same edge and in the same distance band. One was called a strike, the other a ball.
- **Result:** at the same edge +3.57 points after a wrong strike and −1.62 after a correct ball, a difference of +5.19 (4.73 to 5.62). At other edges −0.13 (−0.47 to 0.22). The same-edge difference is positive in all 11 seasons.
- **Source:** `same_take_results.csv`

## 5. By distance from the wrong call

- **Question:** "same edge" is only a direction. Is the increase near the spot itself?
- **Result:** the difference falls from +10.21 points (0–3 inches) to +7.28 (3–6), +5.96 (6–12) and −0.01 (over 12). At the same edge, +2.96 remains beyond 12 inches.
- **Source:** `distance_results.csv`

Experiments 4 and 5 were repeated without a model by exact matching on count and both pitch locations, with similar results: +5.74 points at the same edge, and +9.71, +9.08, +6.24 and −0.09 by distance.

## What is not settled

- **Umpires:** a batter who already knows an umpire calls that spot a strike may chase there regardless of this call. Statcast does not identify the umpire.
- **Design history:** experiments 3–5 were designed after earlier results were seen. In experiment 4 the simulation check failed at first; a bias correction was added before any real result was seen, and it then passed narrowly.
- **Reach:** only about 4% of the pitches after wrong strikes land within 3 inches of the call, so the change in a batter's overall chase rate is small.
- **Not run:** balls wrongly called on pitches inside the zone.

## Experiments 3 to 5 with the revised model

- **Question:** do the results hold with a better model of expected swings?
- **Model:** R² on unseen games 27.1% against 24.3%. Specified in [PLAN.md](PLAN.md), amendment 6.
- **Result:** the pattern holds. Points after bias correction (95% CI):

| Test | Old model | Revised model | Revised, before bias correction |
| --- | --- | --- | --- |
| 3. Against his own count-corrected average | +0.97 (0.69 to 1.25) | +0.94 (0.66 to 1.22) | +0.24 (−0.04 to 0.50) |
| 3. Same game | +0.93 (0.64 to 1.22) | +0.95 (0.64 to 1.26) | +0.42 (0.31 to 0.87) |
| 3. Same edge minus other edges | +4.36 (3.84 to 4.88) | +3.41 (2.93 to 3.89) | +3.34 (2.85 to 3.80) |
| 4. Wrong strike minus correct ball, same edge | +5.68 (5.23 to 6.13) | +4.66 (4.23 to 5.08) | +4.19 (3.76 to 4.60) |
| 4. All later pitches | +2.44 (2.15 to 2.72) | +2.17 (1.89 to 2.44) | +1.70 (1.44 to 1.99) |
| 5. Within 3 inches | +10.6 (9.2 to 12.1) | +9.7 (8.3 to 11.2) | +9.3 (7.8 to 10.5) |
| 5. Within 3 inches minus beyond 12 | +10.2 (8.6 to 11.7) | +9.3 (7.8 to 10.8) | +9.3 (7.7 to 10.6) |

- **Checks:** lower error than the old model, average error under 1 point at every count and season, corrected simulation error at most 0.10 points: all passed before the results were seen.
- **Against it:** the pre-call check still fails (−2.0 points), and the comparison with the batter's own average includes zero before bias correction. Pitcher hand, left out of the model, could shift the tests by −0.1 to +0.3 points.
- **Source:** `outputs/tables/revised_model/`, `outputs/figures/revised_model/old_and_revised.png`

## Experiment 5 without borderline later pitches

- **Question (the user's):** does the extra chasing within 3 inches come from later pitches that look like strikes?
- **Change:** only later pitches more than 1 inch outside the zone. 4,284 of 5,389 pitches after wrong strikes remain.
- **Result**, points after bias correction (95% CI):

| Distance | More than 1 inch outside | All out-of-zone pitches |
| --- | --- | --- |
| 0–3 inches (test) | +9.6 (7.9 to 11.2) | +9.7 (8.3 to 11.2) |
| 3–6 inches | +7.6 (6.4 to 8.7) | +6.9 (5.9 to 8.0) |
| 6–12 inches | +5.0 (4.3 to 5.7) | +5.5 (4.9 to 6.2) |
| Beyond 12 inches | +0.5 (0.2 to 0.8) | +0.5 (0.1 to 0.8) |

- **Paired difference within 3 inches**, strict minus all, before bias correction: −0.2 points (−0.9 to 0.6).
- Later pitches at most 1 inch outside show +9.9 points (6.6 to 13.0), before bias correction.
- **Limit:** zone height and pitch location are measured with error, so a few pitches over 1 inch outside may still have touched the zone.
- **Source:** `outputs/tables/revised_model/strict_distance_results.csv`, [PLAN.md](PLAN.md) amendment 7
