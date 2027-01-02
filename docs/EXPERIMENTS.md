# Experiment summary

**Finding (final):** after a ball is wrongly called a strike, batters chase later pitches near that spot more. Against the same kind of taken pitch correctly called a ball, the difference is 9.7 points within 3 inches and 0.5 beyond 12 inches.

**Hypothesis (the user's):** the batter tries to cover the area of the wrong call and so swings at more out-of-zone pitches in the rest of the plate appearance (PA).

![The experiments and their results](../outputs/figures/experiments.png)

Data: MLB regular seasons 2015–2025, 3,721,545 out-of-zone pitches. "Swing" means any swing (whiff, foul, foul tip, in play). "Points" are percentage points, after bias correction unless stated. Full tables are in the [README](../README.md#results); the method of each stage, fixed before its own results were seen, is in [PLAN.md](PLAN.md).

## Common setup

- **Zone:** 17-inch plate and the batter's season-average top and bottom, plus the 1.45-inch ball radius.
- **xSwing:** the [expected-swing model](../README.md#xswing-the-expected-swing-model). Predictions never use the same game.
- **Uncertainty:** 1,000 bootstrap resamples of batters. P-values are Holm-corrected over all 19 tests of the project.
- **Bias correction (experiments 3–5):** a wrong call needs a taken pitch, which happens more on days when the batter swings less. PAs simulated with no effect measure the resulting bias.

## 1. Does count change chasing?

- **Question:** must later comparisons hold count equal?
- **Result:** yes. The adjusted swing rate is 14.0% at 0-0, 5.3% at 3-0 and 38.4–44.8% with two strikes. All 907 batters with enough pitches chase more with two strikes than at 0-0.
- **Source:** `count_swing_rates.csv`, `two_strike_gap_summary.csv`

## 2. Wrong against correct strikes (removed)

Removed at the user's request after its pre-call check failed. Its two tests still count in the Holm correction; the result is in the [log](PROGRESS_LOG.md).

## 3. Against the batter's own average

- **Question:** does he swing more after a wrong strike than he usually does?
- **Result:** +0.9 points (95% CI 0.7 to 1.2) against his own average at the same count, and +1.0 (0.6 to 1.3) against the same game. At the edge of the wrong call the increase is 3.4 points (2.9 to 3.9) larger than at other edges.
- **Limit:** the first result is +0.2 (−0.0 to 0.5) before the bias correction.

## 4. Wrong strike against correct ball

- **Question:** does it matter how the same kind of taken pitch was called?
- **Result:** +4.7 points (4.2 to 5.1) at the same edge, +0.5 (0.2 to 0.9) at other edges, +2.2 (1.9 to 2.4) over all later pitches.

## 5. By distance from the wrong call

- **Question:** is the extra chasing near the spot of the wrong call?
- **Result:** +9.7, +6.9, +5.5 and +0.5 points at 0–3, 3–6, 6–12 and over 12 inches.
- **Borderline pitches (the user's question):** counting only later pitches more than 1 inch outside leaves 4,284 of 5,389 pitches within 3 inches and gives +9.6 points (7.9 to 11.2). The paired difference from all pitches, before bias correction, is −0.2 points (−0.9 to 0.6).

Source of experiments 3 to 5: `scripts/run_experiments.py`, `outputs/tables/results.csv`.

## Experiments 4 and 5 by how far outside the first pitch was

- **Question (the user's):** does a wrong strike farther outside the zone bring more extra swings?
- **Result:** the trend is +0.39 points per inch over all later pitches (95% CI 0.11 to 0.66; p = 0.006, Holm 0.011) and +1.83 within 3 inches of the first pitch (0.32 to 3.34; p = 0.017, Holm 0.017).
- **Shape:** not steady. Over all later pitches it is +1.9 to +2.4 from 1 to 4 inches and +4.0 (2.9 to 5.2) beyond 4 inches.
- **Limit:** designed after the main results were seen; few pitches beyond 4 inches; bias from 6 simulated runs at one setting.

Source: `scripts/first_pitch_distance.py`, `outputs/tables/first_pitch_distance.csv`, `outputs/figures/first_pitch_distance.png`.

## What is not settled

- **Umpires:** a batter who already knows an umpire calls that spot a strike may chase there regardless of this call. Statcast does not identify the umpire.
- **Pre-call check:** before the wrong call, batters swing 2.0 points less than the simulation expects. The cause is not known.
- **Design history:** experiments 3–5 were designed after earlier results were seen, and the model was rebuilt on the same seasons. In experiment 4 the first simulation check failed; the bias correction was added before any real result was seen.
- **Reach:** only about 4% of the pitches after wrong strikes land within 3 inches of the call, so the change in a batter's overall chase rate is small.
- **Pitcher's hand**, not in the model, could shift the tests by −0.1 to +0.3 points (`hand_shift.csv`).
- **Not run:** balls wrongly called on pitches inside the zone.
