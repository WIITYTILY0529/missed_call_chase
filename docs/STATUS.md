# Status

Updated 2026-12-31. History is in [PROGRESS_LOG.md](PROGRESS_LOG.md); the method is in [PLAN.md](PLAN.md).

| Step | State |
| --- | --- |
| Count check and batter check | Done |
| Calibration and simulation checks | Passed |
| Wrong-call test, placebos, baseline regression | Done |
| Same-plate-appearance test (PLAN amendment 2) | Not run: simulation check failed, waiting for the user |
| Test B (wrong balls) | Out of scope |
| Robustness runs in the original plan (next pitch only, 0-inch and 2-inch minimums) | Not run |

## What is known (first analysis)

- After a wrong strike, batters chase 1.07 points more (95% CI 0.78 to 1.35) with count, batter and pitch held equal.
- The placebo failed: the gap before the call is +1.63 points (+1.11 beyond 3 inches). The extra chasing cannot be credited to the call.
- Numbers and their source files are in the [README](../README.md#results).

## Decision for the user

- How to handle the -0.56 point bias found by the simulation before running the same-plate-appearance test. See the [log](PROGRESS_LOG.md).
