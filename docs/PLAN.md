# Analysis plan

Written on 2026-12-31, before any swing outcome was looked at. "Agent" is Claude Code, which drafted the plan.

**Question:** With count, pitch and batter held equal, does an earlier incorrect call change the chance of swinging at a later out-of-zone pitch in the same plate appearance (PA)?

## Data

- Statcast regular seasons 2015–2025, read in place from the shared archive. The user excluded 2026.
- **Zone:** 17-inch plate and the batter's season-average `sz_top`/`sz_bot`, plus the ball radius. Averages avoid pitch-to-pitch noise. Batters under 100 pitches in a season are dropped.
- **Wrong strike:** `called_strike` on a pitch 1–3 inches outside.
- **Wrong ball:** `ball` or `blocked_ball` on a pitch 1–3 inches inside.
- The 1-inch minimum guards against tracking error. The 3-inch maximum keeps the comparison to close pitches.
- **Outcome:** swing or no swing on each later out-of-zone pitch. Bunt attempts and pitchouts are excluded.
- Later out-of-zone pitches after a wrong strike (missed by over 1 inch, no 3-inch cap, all batters): 18,243 in 2015, 14,405 in 2019 and 6,768 in 2025. These come from a one-off feasibility count that is not saved in this project.

## First check: does count affect swing rate?

- **Data:** all out-of-zone pitches, 2015–2025, without splitting swing rates by wrong and correct calls, so Tests A and B stay unseen.
- **Raw:** swing rate, pitch total and 95% CI for each of the 12 counts.
- **Adjusted:** the same rates with batter-season, pitch location, pitch type, speed and platoon side held equal.
- **Balance:** how often each count occurs in the wrong-call and correct-call groups. Count can distort A or B only if it affects swings and differs between groups.
- **Agent's expectation:** the most chasing with two strikes, the least at 3-0.
- Report this before running A and B, then wait for the user's OK. The agent recommends keeping the count control either way.

## Comparison

- A wrong call also changes the count, so comparing with all other PAs would mix the two effects.
- **Test A:** after a wrong strike, against after a correct strike 1–3 inches inside the edge.
- **Test B:** after a wrong ball, against after a correct ball 1–3 inches outside the edge.
- Each test uses PAs with exactly one such close call of its type, and every later pitch in the PA, whatever its pitch number.
- **Model:** linear probability of a swing, with batter-season effects and controls for current count, distance and direction outside the zone, pitch type, speed, platoon side and pitch number. Standard errors are clustered by batter.

## Fixed before running

- **Agent's expectation:** A is +0.5 to +1.5 percentage points and B is near zero. A zero or negative A would contradict it.
- **Report:** effect, 95% CI, and raw and Holm-corrected p-values for A and B, whatever they show.
- **Robustness (secondary):** next pitch only; 0-inch and 2-inch minimums; results by season.
- **Placebo:** the same model on out-of-zone pitches before the call. An effect there means the groups already differed.

## Limits

- Wrong and correct calls differ in the earlier pitch's location, which may itself affect later swings. The placebo cannot rule this out.
- The `umpire` column is empty in the seasons checked (2015, 2019 and 2025), so there is no umpire control.

## Open decisions for the user

- Whether to limit Tests A and B to PAs with exactly one close call. The agent recommends it because it keeps the groups clean, but it drops some PAs.
- Whether to add calls missed by more than 3 inches as a separate secondary check.

# Amendment: count-adjusted test (2026-12-31)

Written after the count check and before any swing rate was split by incorrect and correct calls. The original plan above is unchanged.

**The user's hypothesis:** when the umpire wrongly calls a ball a strike, the batter tries to cover a wider zone and so swings at more balls. The question is how large that effect is after neutralizing count, and with what statistical confidence.

## Changes to the original plan

- **Test B (wrong balls) is out of scope**, because the hypothesis is about balls called strikes.
- **"Exactly one close call" now means exactly one so far.** The original rule dropped a plate appearance if a second close called strike came later. That uses the future: taken pitches just outside are more likely to be called strikes by an umpire with a wide zone, so more takes would be dropped after wrong calls, which could create a false positive effect. A pitch now counts from after the first close called strike up to and including the second.
- **Pitches after an earlier called strike missed by over 3 inches are dropped** in both groups.
- **Pitch number** enters as extra two-strike fouls (0, 1, 2, 3+), because balls plus strikes already fix the rest of it.

## Count-adjusted estimate

1. Fit swing (1/0) on correct-strike pitches only, by least squares: count, pitch location cells, pitch type, speed, platoon side, extra fouls and batter-season. Each batter also has his own two-strike effect. Batter-season levels and batter two-strike effects are shrunk with normal (empirical Bayes) distributions.
2. Predict every pitch in both groups with a model that did not see its game (5 folds by game, seed 20261231).
3. Count-adjusted swing = observed swing − expected effect of its count + average count effect over both groups. Report group averages only.
4. **Effect** = mean(observed − expected) after wrong strikes − the same after correct strikes.
5. Uncertainty: 1,000 bootstrap resamples of batters, refitting everything. 95% CI from percentiles; two-sided p-value from the estimate divided by its bootstrap standard error.

The original Test A regression runs on the same pitches as the baseline. The two p-values are Holm-corrected together.

## Checks that must pass before the test is run

- **Calibration:** in held-out correct-strike games, actual and expected swing rates differ by less than 1 percentage point at every count.
- **Simulation:** with simulated swings on the real pitches and a true effect of 0 or +1 point, the average estimate over 100 simulations is within 0.1 point of the truth.

## Placebo

The same method on out-of-zone pitches before the first close called strike, grouped by whether that later call was wrong or correct. A pitch 1–3 inches outside that was taken and called a strike would itself be the call, so it cannot appear before it. That may distort the placebo near the zone, so it is also reported for pitches more than 3 inches outside only.

# Amendment 2: same plate appearance, against the batter's own average (2026-12-31)

Written after the results of the first analysis (amendment 1) were seen, and before any swing rate under these new definitions was seen. The user redefined the groups.

**The user's hypothesis:** after a ball is wrongly called a strike, the batter widens his swing range to cover that area, and swings at more out-of-zone pitches in the rest of that plate appearance.

## Definitions

- **Wrong call:** a called strike more than 1 inch outside the zone (ball radius included). No upper limit. The location of earlier pitches is not matched.
- **Exposed pitches:** out-of-zone pitches after the first wrong call, until the end of the same plate appearance (130,151).
- **Comparison pitches:** out-of-zone pitches with no wrong call so far in the plate appearance (3,473,217). The wrongly called pitch itself belongs here, because the batter decided on it before the call.
- **Left out of both:** pitches whose only earlier wrong calls missed by 1 inch or less (118,177).
- **Outcome:** any swing. Bunts, pitchouts and intentional balls are excluded.

## Comparisons

1. **Main: the batter's own average.** Expected swing probability for the same batter and season at the same count on a similar pitch, learned from comparison pitches only (the two-stage model of amendment 1, all 12 counts). Effect = mean(observed − expected) for exposed pitches − the same for comparison pitches.
2. **Secondary 1: same game.** As above, minus the mean(observed − expected) of the comparison pitches in the same game.
3. **Secondary 2: same edge.** Among exposed pitches, mean(observed − expected) at an edge (inside, away, high, low) where a wrong call already happened in the plate appearance, minus the same at other edges.

95% CI and two-sided p-values from 1,000 bootstrap resamples of batters, refitting the model. These three and the two tests already run are Holm-corrected together (5 tests).

## Checks before the test

- **Calibration:** held-out gap below 1 point at every count, on comparison pitches.
- **Simulation:** whole plate appearances are simulated pitch by pitch, so a wrong call can only follow a taken pitch and changes the count, as in real games. Pitches are drawn from real ones at the same count, season and handedness. Batters differ by season, by two-strike response, by game and by edge, with variances estimated from comparison pitches; umpires differ in zone size. True effect 0 or +1 point, 10 simulations each. The average error of the main estimate must be below 0.1 point. To reduce noise, the error is measured with the true swing probabilities on the evaluated games; simulated swings are used for fitting and are reported too.
- If either fails, stop before the test and show the user.
- **Placebo, reported whatever it shows:** out-of-zone pitches before the first wrong call, against plate appearances with no wrong call. Compared with the same number from the zero-effect simulations, because the grouping uses a later call.

# Amendment 3: count-corrected own average, with a bias correction (2026-12-31)

Written after the simulation check of amendment 2 failed and before any swing rate after wrong calls was seen under its definitions. Groups are as in amendment 2.

- **Main comparison, chosen by the user: the batter's own season average, corrected for count.** Expected swing = batter-season level + effect of the count + the batter's own two-strike response. Pitch location, type and speed are not held equal.
- **Reference:** the same with pitch location, type, speed, handedness and two-strike fouls held equal. Estimate and interval only, no test.
- **Secondary 1 (same game)** uses the main comparison. **Secondary 2 (same edge)** needs pitch location held equal, so it uses the reference model.
- **Bias correction.** Wrong calls only follow taken pitches, so exposed plate appearances over-represent days when the batter swings less. The simulated estimate at zero true effect is subtracted from each real estimate.
  - Six simulations each at day-to-day variance 0.64, 1 and 1.44 times the first estimate. The variance is then set so that the day-to-day variance *measured in simulated data* equals the one measured in real comparison pitches, and the bias is read off a straight line in that variance.
  - The corrected standard error combines the batter bootstrap, simulation error and the sampling error of the day-to-day variance (bootstrap of batters).
  - Also reported with the day-to-day standard deviation 20% lower and higher.
- **Check:** in six simulations with a true effect of +1 point, the corrected main estimate must be within 0.1 point of the truth on average. If not, stop.
- Uncorrected and corrected results are both reported. Holm correction covers the corrected main and secondary tests and the two earlier tests (5 in total). Seasons use the overall bias.
- **Placebo:** as in amendment 2, compared with the zero-effect simulations.
- **Bias source by comparison, fixed before the test:** the main and same-edge estimates use the bias measured with true swing probabilities, which has the same expected value and less noise. The same-game estimate uses the bias measured with simulated swings: the wrongly called pitch is never a swing and sits in its own game's comparison average, which true probabilities miss.

# Amendment 4: wrong strike against correct ball after the same taken pitch (2026-12-31)

Requested by the user after the same-plate-appearance results. Question: is the extra chasing at the same edge caused by the wrong call, or by having just seen a pitch there?

- **Events:** every pitch more than 1 inch outside that the batter took, with no earlier wrong call in the plate appearance. It was called a strike (wrong) or a ball (correct).
- **Outcome:** observed − expected swing on every later out-of-zone pitch of the plate appearance. A pitch can follow several events. Groups are set by the event's call only: later calls do not move or drop a pitch, so the ball group can contain a later wrong call, which makes the estimate slightly too small.
- **Expected swing:** the reference model (count, pitch and batter), plus the mean held-out residual of comparison pitches in the same count × edge × distance cell. The model adds count and location effects, but two-strike swings may rise more near the zone; this removes that error.
- **Comparison:** wrong minus correct within the same edge and distance band of the taken pitch (1–1.5, 1.5–2, 2–2.5, 2.5–3, 3–4, 4–6, 6+ inches), weighted by the pitches after wrong calls.
- **Test 1 (main):** later pitches at the same edge as the event. **Test 2:** all later pitches. Other edges are reported without a test.
- 95% CI and p from 1,000 bootstrap resamples of batters with expected swings held fixed. Holm correction over all 7 tests so far.
- **Check:** six simulations with no effect and six with +1 point; the average error of both tests, measured with true probabilities, must be below 0.1 point. No bias correction is applied. If it fails, stop.
- The earlier same-edge and other-edge averages are recomputed with the added cell correction, as a check on that result.

## Change to amendment 4 after its check failed, before any real result was seen

The first check failed: with no effect the method returned about -0.5 points at the same edge. A likely reason is the count adjustment: strikes gained by swinging come more often from days when the batter swings more, strikes gained by a wrong call do not.

- The rule "no bias correction, stop if it fails" is replaced by the correction of amendment 3. Zero-effect simulations at 0.64, 1 and 1.44 times the matched day-to-day variance (six each) give the bias, and it is subtracted. Its error combines simulation error and the sampling error of the variance.
- **Check:** in the six +1 point simulations, the corrected error of both tests must be below 0.1 point. If it fails, stop.
- Uncorrected and corrected results are both reported, with the day-to-day standard deviation 20% lower and higher.

# Amendment 5: distance from the wrongly called pitch (2026-12-31)

Requested by the user after the results of amendment 4. "Same edge" only means the same direction. Question: does the extra chasing concentrate near the spot of the wrong call?

- **Events, groups and outcome** as in amendment 4. **Distance:** straight-line distance at the plate between the taken pitch and the later pitch, in bands 0–3, 3–6, 6–12 and 12+ inches.
- **Extra control:** position along the edge, in five bands (below, lower third, middle third, upper third, above the zone for inside/away; the same across the plate for high/low). It is added to the taken pitch's cell and to the expected-swing correction (count × edge × distance outside × position, cell means shrunk by n / (n + 20)). Without it, distance bands could differ only because wrong calls are rarer at corners.
- **Test 1 (main):** wrong minus correct, later pitches within 3 inches. **Test 2:** that difference minus the difference beyond 12 inches.
- Reported without a test: the other bands, and all bands split by same and other edge.
- **Agent's expectation, from the user's hypothesis:** the difference falls as distance grows. A flat pattern would mean batters react to the direction or the count of the call, not to its spot.
- Bias correction from eight zero-effect simulations; check with eight +1 point simulations. Corrected error of both tests must be below 0.2 point (the near band is small). If it fails, stop.
- 1,000 bootstrap resamples of batters, expected swings fixed. Holm correction over all 9 tests.

# Amendment 6: revised model of expected swings, and experiments 3 to 5 again (2027-01-01)

Requested by the user after verifying each input ([FEATURE_VERIFICATION.md](FEATURE_VERIFICATION.md)). The hypothesis, groups, 1-inch minimum, seasons, events, outcomes and metrics stay as in amendments 2 to 5. Written before any result of the revised model was seen.

**Expected swing** = batter's level that season + league count effect of that season + batter's own response at 0, 1 and 2 strikes + batter's own response at each of the 4 edges + league location (36 groups, and 180 regions by count as a correction) + league pitch group (fastball, breaking ball, offspeed, other) by location (36). Speed, same-handedness and extra fouls are removed.

- **Fitting:** least squares for count, location and pitch group within batter-seasons; then the batter's level and responses, the count × region means and the group × location means are fitted in turn to what is left, 6 rounds. Level and responses are shrunk by their estimated variance, cell means by n / (n + 20). Trained on comparison pitches, without the game being predicted.
- **Experiment 3, main and same-game tests:** level, count effect of the season and strike responses only, the user's definition. Refitted in every bootstrap resample, as before. Its same-edge test uses the full model with expected swings held fixed in the bootstrap, as experiments 4 and 5 do (before, it was refitted).

**Old against new model.** Mean squared error on unseen games over comparison pitches, shown as R². Old = the expected swing of experiment 5. 95% interval of the difference from 1,000 batter resamples. Each change is also tried alone on the old model. Second measure: average error by count, count and season, edge and distance, and its spread over batters' edges.

**Bias:** one set of simulated seasons serves all three experiments. Simulated batters have the revised model's own responses, plus leftover batter-season-edge and day-to-day variation as measured in real comparison pitches. Zero effect: 6 simulations at each of 0.64, 1 and 1.44 times the day-to-day variance, bias read off a straight line at the variance that matches real data. Effect of +1 point: 12 simulations.

**Stop and show the user if any of these fails:**

1. The new model's error is lower than the old one's, whole 95% interval.
2. Average error under 1 point at every count, overall and in each season.
3. Corrected error under 0.2 point for all 7 tests in the +1 point simulations.

**Tests:** the same 7 (experiment 3: main, same game, same edge; 4: same edge, all later; 5: within 3 inches, and that minus beyond 12 inches). They count as new, so Holm covers 16.

**Also reported:** share of same-handed pitchers among wrong-call and comparison pitches by edge and pitch group (no swings used); the pre-call check of experiment 3; results by season.

**Limits known in advance:** the design follows earlier results on the same seasons, so this is a recheck and not independent confirmation. The inputs were chosen on these seasons too, so the gain over the old model may be slightly too high.

# Amendment 7: experiment 5 without borderline later pitches (2027-01-01)

Requested by the user after the results of amendment 6. Question: does the extra chasing within 3 inches come from later pitches so close to the zone that they look like strikes?

- **Change:** only later pitches **more than 1 inch** outside the zone are counted, the minimum already used for wrong calls. Everything else is experiment 5 of amendment 6: events, groups, distance bands and the revised model's expected swings.
- **Test:** wrong strike minus correct ball, later pitches within 3 inches. One new test, so Holm covers 17.
- **Reported without a test:** the other bands; the later pitches at most 1 inch outside; and the strict estimate minus the earlier one, with a paired interval.
- **Bias** from the same 18 zero-effect simulated seasons as amendment 6, with the same filter. **Check** with the 12 seasons at +1 point: corrected error under 0.2 point, otherwise stop.
- **Reading, fixed in advance:** an estimate near +9.7 means borderline pitches do not cause the effect; a much smaller one supports the user's concern.
- 1,000 batter resamples, expected swings fixed, same seed.
- **Known before the test** (no swings used): after wrong strikes the later pitches within 3 inches are 2.36 inches outside on average, after correct balls 2.28.
