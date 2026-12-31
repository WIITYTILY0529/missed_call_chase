# Status

Updated 2026-12-31. History is in [PROGRESS_LOG.md](PROGRESS_LOG.md); the method is in [PLAN.md](PLAN.md).

| Step | State |
| --- | --- |
| Count check and batter check | Done |
| Calibration and simulation checks | Passed |
| Wrong-call test, placebos, baseline regression | Done |
| Same-plate-appearance test (PLAN amendment 2) | Done, with a bias correction (amendment 3) |
| Test B (wrong balls) | Out of scope |
| Robustness runs in the original plan (next pitch only, 0-inch and 2-inch minimums) | Not run |

## What is known

- Same plate appearance: batters chase 0.97 points more than their own count-corrected average (95% CI 0.69 to 1.25); 0.33 before the bias correction.
- The increase is at the edge where the wrong call was made.
- The placebo does not match the simulation, so the size is less certain than the interval suggests.
- First analysis (wrong against correct strikes): +1.07 points, but its placebo failed.
- Numbers and their source files are in the [README](../README.md#results).

## Decision for the user

- Whether to compare with pitches taken at the same edge and correctly called balls. It would show whether the same-edge increase comes from the wrong call or from having seen a pitch there.
