# Status

Updated 2027-01-01. History is in [PROGRESS_LOG.md](PROGRESS_LOG.md); the method is in [PLAN.md](PLAN.md).

| Step | State |
| --- | --- |
| Count check and batter check | Done |
| Experiment 2, wrong against correct strikes | Removed at the user's request; result in the log |
| Same-plate-appearance test (PLAN amendment 2) | Done, with a bias correction (amendment 3) |
| Wrong strike against correct ball (amendment 4) | Done, with a bias correction |
| By distance from the wrong call (amendment 5) | Done, with a bias correction |
| Evidence for the model's inputs; predicted against actual season rates | Done |
| Feature verification 01, batter's level (checks A, B, D) | Done |
| Feature verification 02, count (checks A to D) | Done |
| Feature verification 03, two-strike response | Done |
| Feature verification 04, location (checks A to C) | Done |
| Feature verification 05, pitch type in three groups (checks A to D) | Done |
| Feature verification 06, speed | Done; removed from the revised model |
| Feature verification 07, same-handedness | Done; removed from the revised model |
| Feature verification 08, extra fouls | Removed from the revised model without checks |
| Revised model (amendment 6) and experiments 3 to 5 again | Done; all checks passed first |
| Experiment 5 without borderline later pitches (amendment 7) | Done; +9.6 points within 3 inches against +9.7 |
| Test B (wrong balls) | Out of scope |
| Robustness runs in the original plan (next pitch only, 0-inch and 2-inch minimums) | Not run |

## What is known

- Same plate appearance: batters chase 0.97 points more than their own count-corrected average (95% CI 0.69 to 1.25); 0.33 before the bias correction.
- The increase is at the edge where the wrong call was made. It does not appear when the same kind of taken pitch was correctly called a ball: the difference is 5.19 points (95% CI 4.73 to 5.62).
- It falls with distance from the wrongly called pitch: +10.21 points within 3 inches, none beyond 12 inches.
- Swings before the wrong call do not match the simulation, so the size is less certain than the interval suggests.
- With the revised model (R² 27.1% against 24.3% on unseen games) the pattern holds; the effects by edge and distance are 8–22% smaller and the two against his own average and the same game barely change: +9.7 points within 3 inches, +4.7 at the same edge, +0.9 against his own average (after bias correction).
- Numbers and their source files are in the [README](../README.md#results).

## Open

- Before the wrong call, batters swing 2.0 points less than the simulation expects. The cause is not known.
- The revised model ignores the pitcher's hand. From the mix of hands, this could shift the tests by −0.1 to +0.3 points.
- Umpires are not identified, so a batter's prior knowledge of the umpire's zone is not separated from his reaction to the call.
