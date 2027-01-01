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
| Revised model (amendment 6) | In progress |
| Test B (wrong balls) | Out of scope |
| Robustness runs in the original plan (next pitch only, 0-inch and 2-inch minimums) | Not run |

## What is known

- Same plate appearance: batters chase 0.97 points more than their own count-corrected average (95% CI 0.69 to 1.25); 0.33 before the bias correction.
- The increase is at the edge where the wrong call was made. It does not appear when the same kind of taken pitch was correctly called a ball: the difference is 5.19 points (95% CI 4.73 to 5.62).
- It falls with distance from the wrongly called pitch: +10.21 points within 3 inches, none beyond 12 inches.
- Swings before the wrong call do not match the simulation, so the size is less certain than the interval suggests.
- Numbers and their source files are in the [README](../README.md#results).

## Open

- The revised model will ignore the pitcher's hand, which changes chasing of inside and away pitches by 8 to 31 points. Its influence on experiments 4 and 5 was not tested.
- The effect of pitch type depends on location, which the model ignores (1.61 points of R²). Its influence on the experiments was not tested.
- Batters have their own location habits by edge, which the model ignores (1.22 points of R²). Their influence on experiments 4 and 5 was not tested.
- Separate batter responses at 0, 1 and 2 strikes predict better than the two-strike response alone. The approach for a revised model is agreed and recorded in [FEATURE_VERIFICATION.md](FEATURE_VERIFICATION.md#agreed-approach-for-the-revised-model-not-built); it is not built.
- The league's count effect drifts over 2015–2025 and the model uses one for all seasons. Its influence on experiments 3 to 5 was not tested. Count effects by season are part of the same approach.
- Umpires are not identified, so a batter's prior knowledge of the umpire's zone is not separated from his reaction to the call.
