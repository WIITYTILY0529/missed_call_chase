# Status

Updated 2027-01-02. **Final.** History is in [PROGRESS_LOG.md](PROGRESS_LOG.md); the method is in [PLAN.md](PLAN.md).

| Step | State |
| --- | --- |
| Experiment 1, count and batter checks | Done |
| Experiment 2, wrong against correct strikes | Removed at the user's request; result in the log |
| Feature verification 01 to 08 | Done; speed, same-handedness and extra fouls left out |
| xSwing model (PLAN amendment 6) | Final; R² 27.1% on unseen games |
| Experiments 3 to 5 with it | Final |
| Experiment 5 without borderline later pitches (amendment 7) | Final |
| Experiments 4 and 5 by how far outside the first pitch was | Done; its two trends are in the Holm correction (19 tests) |
| Wrong balls; next pitch only; 0-inch and 2-inch minimums | Not run |

## What is known

- Against a correct ball, batters chase 9.7 points more within 3 inches of the wrong call and 0.5 beyond 12 inches; 9.6 without borderline pitches.
- At the same edge the difference is 4.7 points. Over the rest of the PA batters chase 0.9 points more than their own average, which depends on the bias correction.
- Numbers and their source files are in the [README](../README.md#results).
- The extra chasing rises by 0.4 points per inch the wrong strike was outside, mostly because of calls over 4 inches outside.

## Open

- Before the wrong call, batters swing 2.0 points less than the simulation expects. The cause is not known.
- Umpires are not identified, so a batter's prior knowledge of the umpire's zone is not separated from his reaction to the call.
- The pitcher's hand is not in the model; it could shift the tests by −0.1 to +0.3 points.
