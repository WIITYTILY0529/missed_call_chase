# Progress log

Newest first.

## 2026-12-31: count-adjusted wrong-call test

**Requested by the user:** how large the effect of a ball wrongly called a strike is on later chasing after neutralizing count, and with what statistical confidence.

**Done**

- Amended the plan before seeing any swing rate by group (commit `ef22c20`), then ran calibration and simulation (passed), then the test once.
- Tests run on the hypothesis so far: 2 (count-adjusted estimate and baseline regression), Holm-corrected together.

**Results:** see the [README](../README.md#results). The effect after the call is +1.07 points; the placebo before the call is +1.63 and +1.11. The agent expected +0.5 to +1.5 for the effect and near zero for the placebo; the placebo expectation was wrong.

**Choices made by the agent**

- Replaced "exactly one close call" with "exactly one so far", because the first rule used later pitches.
- Dropped pitches after an earlier called strike missed by over 3 inches, as recommended in the plan.
- Added the placebo beyond 3 inches, before any result was seen.
- Calibration passed narrowly: 0.94 points at 0-2 against a limit of 1.

## 2026-12-31: count check and batter check

**Requested by the user:** status and log files, the first check only, results by season, results as an image, and a check of whether the count effect comes from the batters.

**Done**

- Built labelled pitch tables for 2015–2025: 3,721,545 out-of-zone pitches after exclusions.
- Ran the count check, pooled and by season. Tests A and B were not run, and no swing rate was split by incorrect and correct calls.
- Ran the batter check. It was added after the count result was seen and is not in the original plan.

**Results:** see the [README](../README.md#results). The agent's expectation (most chasing with two strikes, least at 3-0) matched.

**Choices made by the agent**

- Intentional balls are excluded along with bunts and pitchouts. The plan did not mention them; 2015–2016 has 6,363 with recorded locations.
- Hit-by-pitches count as no swing.
- Pitch location is controlled with 36 cells: nearest edge (inside, away, high, low) by nine distance bands.
- Pitches with no recorded speed (24) are dropped from the models.
- The batter check compares all two-strike counts with 0-0. It needs 200 out-of-zone pitches in each per batter, or 50 in each per season for the year-to-year correlation.

## 2026-12-31: project created

- Created the project scaffold and saved the plan before any swing outcome was looked at.
