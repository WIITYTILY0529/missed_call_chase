# Feature verification

> This is the record of how the inputs of the final xSwing model were chosen. "The model" and "the present model" below mean the earlier version, which is no longer in the repository; neither are the scripts named below. The tables and figures are kept. The final model is in the [README](../README.md#xswing-the-expected-swing-model).

Checks each input of the expected-swing model one at a time. These are checks of the model, not tests of the wrong-call hypothesis, so they do not enter its Holm correction.

Each feature has a numbered folder, and each check in it a letter:

- `outputs/figures/feature_verification/NN_<feature>/<letter>_<check>.png`
- `outputs/tables/feature_verification/NN_<feature>/<letter>_<check>.csv`
- `scripts/feature_verification/NN_<feature>.py` and `NN_<feature>_plot.py`

## 01. Batter's level by season

**Claim (the user's):** the level is a characteristic of the batter himself, and having one per season explains swinging. "Characteristic" here means that batters differ and keep their value, not that the number identifies one batter: many share similar levels.

### Design, written before running

Data: out-of-zone pitches with no wrong call so far in the PA, 2015–2025. The model is the reference model without the count × location correction. The level of a batter-season is what remains of his swinging after count, location, pitch type, speed, handedness, extra fouls and his two-strike response.

| Check | Question | Method | Result that would count against the claim |
| --- | --- | --- | --- |
| A. Split half | Is the level more than chance? | Split each season's games at random into halves and fit the whole model separately on each. Correlate the two levels (before pulling towards the average), relative to the season average, for batter-seasons with at least 300 pitches. 10 splits; 1,000 batter resamples. Reference: the other half of a random batter of that season | Correlation near 0 |
| B. Shuffled labels | Does it work because it is *his* level? | On unseen games, give each batter-season with at least 300 pitches the level of a random one from the same season, 1,000 times. Everything else, including the two-strike response, stays his own. Compare R² with his own level and with the season average | Shuffled levels explain about as much |
| D. Level models | Is a level per season needed? | R² on unseen games with no level (season average only), one career level, or one level per season. Only the level changes. 1,000 batter resamples. Also split by pitches seen in the season | Season level no better than career level |

Check C (batters who changed teams) was proposed and not run, at the user's request. Team and home-park effects are therefore not separated from the batter.

Agent's expectations: A about 0.9; B the gain disappears when shuffled; D season beats career, by much less than career beats no level.

### Results

**A. Split half.** The level in one random half of a season's games correlates 0.863 (95% CI 0.850 to 0.874) with the other half, and −0.005 (−0.015 to 0.005) with the other half of a random batter. For a full season this implies a reliability of 0.926 (0.919 to 0.933, Spearman–Brown). Sample: 4,062 batter-seasons, 1,081 batters.

![Split half](../outputs/figures/feature_verification/01_batter_level/A_split_half.png)

**B. Shuffled labels.** His own level raises R² on unseen games by 1.66 points over the season average. Another batter's level lowers it by 1.68 on average, and none of 1,000 shuffles raised it (best −1.53; p = 0.001, the smallest value 1,000 shuffles can give).

![Shuffled labels](../outputs/figures/feature_verification/01_batter_level/B_shuffled_labels.png)

**D. Level models.** Change in R² on unseen games, percentage points (95% CI):

| Out-of-zone pitches that season | Batter-seasons | Career level instead of none | Season level instead of career level |
| --- | --- | --- | --- |
| All | 6,631 | +1.58 (1.40 to 1.78) | +0.079 (0.061 to 0.098) |
| 800 or more | 1,811 | +1.56 (1.32 to 1.88) | +0.113 (0.091 to 0.137) |
| 300 to 799 | 2,251 | +1.57 (1.39 to 1.74) | +0.072 (0.047 to 0.097) |
| Under 300 | 2,569 | +1.70 (1.51 to 1.90) | **−0.081 (−0.140 to −0.026)** |

R² is 19.29% with no level, 20.87% with a career level and 20.95% with a season level.

![Level models](../outputs/figures/feature_verification/01_batter_level/D_level_models.png)

### Reading

- The level differs between batters, repeats within a season, and explains swinging only when attached to the right batter.
- A career level already gives 95% of the gain (1.58 of 1.66 points). The season-by-season part adds 5%, and for batters with under 300 pitches it predicts worse than the career level.
- Against the agent's expectations: A was slightly lower than the expected 0.9. In B the gain did not just disappear; a wrong batter's level did harm. D went as expected overall, but not for batters with few pitches.

### Limits

- Both halves of a season share the team, home park and the way pitchers work the batter. A, B and D cannot separate these from the batter himself; check C would have tested team and park.
- The career level uses all his seasons, later ones included, so D compares descriptions, not forecasts.
- In D only the level changes; the other coefficients are not fitted again. In B the two-strike response stays his own.

**Source:** `scripts/feature_verification/01_batter_level.py`, `outputs/tables/feature_verification/01_batter_level/`

## 02. Count

**Questions (the user's):**

1. Is the swing rate by count a batter's own characteristic too?
2. If every batter gets the same count adjustment, is the league's swing rate by count reliable, for example from year to year?

### Design, written before running

Same pitches as feature 01. Location, pitch type, speed, handedness, extra fouls and the count × edge × distance correction are removed first. A batter's **count deviation** is how far he is above or below his own level of that season at a count, beyond what the league does at that count.

| Check | Question | Method | Result that would count against it |
| --- | --- | --- | --- |
| A. Batter split half | 1 | Split games at random into halves. Correlate each batter's career deviation at each count between halves (at least 50 pitches at that count in each half). The covariance between halves gives the spread of true deviations without noise. 10 splits, 1,000 batter resamples | Correlation and spread near 0 |
| B. Batter year to year | 1 | The same between consecutive seasons (at least 50 pitches at that count in both) | Near 0 |
| C. Batter models | 1 | R² on unseen games: no own count response; own two-strike response (as the model has now); own deviation at all 12 counts, each pulled towards 0. Then shuffle the 12-count profiles among batters 1,000 times | No gain over the league's count effect, or shuffled profiles do as well |
| D. League by season | 2 | Fit the model separately in each of the 11 seasons. For each count: change from year to year, and spread between seasons beyond sampling error (Cochran's Q, Holm-corrected over 12 counts; 300 batter resamples for the errors). Also the R² lost by using last season's count effects. The correlation across the 12 counts is reported, but is high almost by construction because counts differ so much | Changes that are large next to the differences between counts |

A and B are also given for counts grouped by strikes.

Agent's expectations: batters do differ, mostly by strikes, with half-to-half correlations of 0.3 to 0.7; all 12 counts add under 0.1 points of R² to the two-strike response. League correlation above 0.99, with changes of about 1 point that are partly more than chance, and under 0.01 points of R² lost.

### Results

**A and B. Batters' own count deviations** (all counts in `A_batter_split_half.csv` and `B_batter_year_to_year.csv`; 95% CI):

| Counts | Half to half, career | Season to season | Spread of true deviations, SD in points |
| --- | --- | --- | --- |
| 0 strikes | 0.71 (0.68 to 0.73) | 0.63 (0.60 to 0.66) | 3.2 |
| 1 strike | 0.43 (0.39 to 0.46) | 0.40 (0.36 to 0.43) | 2.1 |
| 2 strikes | 0.72 (0.69 to 0.74) | 0.64 (0.61 to 0.67) | 3.9 |
| Single counts | 0.33 (1-1) to 0.72 (0-0) | 0.24 (1-1) to 0.63 (0-0) | 2.4 (1-1) to 5.0 (3-2) |

Single counts exclude those with under 100 batters or pairs: 3-0 half to half, and 2-0, 3-0 and 3-1 season to season. The spread is from the half-to-half check.

![Split half](../outputs/figures/feature_verification/02_count/A_batter_split_half.png)
![Year to year](../outputs/figures/feature_verification/02_count/B_batter_year_to_year.png)

**C. Batter models.** R² on unseen games, percentage points:

| Batter's own count response | R² | Gain over none (95% CI) |
| --- | --- | --- |
| None: the league's count effect for everyone | 22.29 | |
| Two strikes only, as in the model now | 22.59 | +0.30 (0.26 to 0.34) |
| All 12 counts | 22.76 | +0.46 (0.42 to 0.52) |

All 12 counts add 0.16 (0.14 to 0.19) to the two-strike response. Giving batters another batter's 12-count profile loses 0.47 on average (1,000 shuffles, all between −0.56 and −0.39; p = 0.001).

![Batter models](../outputs/figures/feature_verification/02_count/C_batter_models.png)

**D. League by season.**

- Correlation with the season before, across the 12 counts: 0.998 to 1.000.
- A count moves 0.46 points a year on average and 2.27 at most (3-0). Counts themselves range from 5.6% to 43.9%.
- Using last season's count effects loses 0.013 points of R². Having no count effects would lose 5.7.
- The movement is not all sampling error: Cochran's Q has Holm p < 0.05 at 8 of 12 counts (not at 0-1, 1-0, 1-1 and 2-0). The spread between seasons beyond sampling error is 0 to 1.2 points.
- **Drift, noticed after seeing the results:** the average of the four two-strike counts minus 0-0 fell from 29.3 points in 2015 to 24.8 in 2025. 0-0 rose from 13.2% to 15.6% and 3-2 fell from 45.8% to 41.6%.

![League by season](../outputs/figures/feature_verification/02_count/D_league_by_season.png)

### Reading

- **Question 1:** batters have their own count habits beyond their overall level, clearest with no strikes and with two. They are a small part of the accuracy next to the league's count effect.
- **Question 2:** the league's effect changes little from one season to the next (0.46 points per count), but it drifts over a decade. The model uses one count effect for 2015–2025.
- **Possible consequence, not tested:** pitches after a wrong strike come at higher strike counts. With one count effect for all seasons, expected swings there are somewhat too low in early seasons and too high in late ones. Part of the decline by season in experiment 3 (+1.87 in 2015 to +0.01 in 2025) could come from this. The all-season averages should be affected less, because the errors have opposite signs.
- Against the agent's expectations: all 12 counts added more than expected (0.16, not under 0.1), the league moved less per year (0.46, not about 1), and last season's effects lost slightly more than expected (0.013, not under 0.01).

### Limits

- A deviation is measured against the batter's own average, so a batter who is high at two strikes tends to be low at none. The rows are not independent pieces of evidence.
- Batters with enough pitches at a count play more than average. Rare counts cover few batters.
- Pitch differences within a location and pitch-type group, such as movement, are not removed.
- Check C leaves out position along the edge, so its R² is not comparable with the 24.3% of experiment 5's model.

**Source:** `scripts/feature_verification/02_count_batter.py`, `02_count_league.py`, `outputs/tables/feature_verification/02_count/`

### How the count effect is separated from location and pitch type

All inputs are fitted in one regression, so the count effect is the difference between counts for the same batter-season on pitches of the same location group, type, speed, handedness and extra fouls. This works because every location and type is thrown at many counts.

- **Example, 0-2 against 0-0, all seasons:** the raw gap is 34.1% − 14.8% = +19.3 points. Different pitches and batters at 0-2 account for −4.6, which leaves an adjusted effect of +23.9.
- **Shown as a rate:** overall swing rate + effect − average effect over all pitches = 28.0 + 23.9 − 13.6 = 38.3%. The average is taken out only for display. In the model, the batter's level is set at 0-0 and the effect is added directly; subtracting the average from both would give the same expected swings.
- **What can remain in it:** pitch differences that are not measured here (movement, or distance within a band), and any count effect that differs by pitch type. The count × location correction handles differences by location. Whether one is needed for pitch type was not checked.

### Proposed model change, not built

Proposed by the user: use the league's count effect of the matching season instead of one for 2015–2025.

- **Form:** 11 count effects per season (121 in total), adjusted as above, not raw swing rates, which would count location and pitch type twice. Everything else stays as it is, including the pooled count × location correction.
- **Checks planned:** R² on unseen games and error by count within each season, old against new; new bias simulations; then experiments 3, 4 and 5 rerun with the same groups, metrics and seed. The present results stay as the baseline.
- **Multiple testing:** the reruns contain 7 tests, so the Holm correction would go from 9 to 16.
- **Agent's expectations:** about 0.02 points of R² gained; a flatter decline by season in experiment 3, with the all-season average moving by less than 0.2 points; little change in experiments 4 and 5.

## 03. Batter's two-strike response

**Question (the user's):** is swinging with two strikes more important and more batter-specific than at other counts? If not, giving only two strikes a batter-specific term overstates it.

### Design, written before running

Same pitches, adjustments and unseen games as check C of feature 02. Every version has the batter's level, the league's count effects and the pitch.

| Check | Method |
| --- | --- |
| A. One group at a time | Give batters their own response in one group of counts only, pulled towards 0 as usual, and measure the R² gained over having none. Groups: 0, 1 or 2 strikes; 0, 1, 2 or 3 balls; each of the 12 counts alone. The spread of true responses (SD) is estimated in the same fit |
| B. Against two strikes | Gain with two strikes minus the gain with each other group, in the same 1,000 batter resamples. Main comparisons: 0 strikes and 1 strike |
| C. Is two strikes enough? | Gain of separate responses at 0, 1 and 2 strikes, and at all 12 counts, over two strikes only |

**Decision rule:** two strikes is more batter-specific if its gain is above both 0 strikes and 1 strike with 95% intervals excluding 0. If either interval includes 0 or favours the other group, the present form singles out two strikes without support.

Each response is measured against the batter's level at his other counts, so a batter who adds more with two strikes also looks low with none. The groups overlap in what they capture.

Agent's expectation: two strikes gains most, 0 strikes comes close behind, and 1 strike is far lower.

### Results

R² with no batter-specific response is 22.29%. Gains on unseen games, in points (95% CI):

| Batter's own response in | Share of pitches | Gain | Two strikes minus this | Spread of true responses, SD |
| --- | --- | --- | --- | --- |
| **2 strikes (model now)** | 31.5% | +0.300 (0.264 to 0.338) | | 5.5 |
| 0 strikes | 38.6% | +0.261 (0.229 to 0.299) | +0.039 (0.009 to 0.067) | 4.5 |
| 1 strike | 29.9% | +0.080 (0.068 to 0.093) | +0.219 (0.184 to 0.259) | 3.3 |
| 0, 1, 2 or 3 balls, one at a time | 6.3–47.4% | +0.020 to +0.070 | +0.230 to +0.280 | 2.1 to 4.1 |
| 0, 1 and 2 strikes, separately | 100% | **+0.460 (0.415 to 0.509)** | −0.161 (−0.181 to −0.141) | |
| All 12 counts, separately | 100% | +0.462 (0.418 to 0.517) | −0.162 (−0.190 to −0.137) | |

The largest gain from a single count is +0.184 at 0-0.

![Gain by count group](../outputs/figures/feature_verification/03_two_strike_response/A_gain_by_count_group.png)

### Reading

- **By the decision rule,** two strikes is more batter-specific than 0 strikes and 1 strike: both intervals exclude 0. The lead over 0 strikes is small, and 0 strikes alone gives 87% of the two-strike gain.
- **The term does not overstate two strikes:** it improves predictions on games the model did not see. What is not supported is stopping there. Separate responses at 0, 1 and 2 strikes gain half as much again, and all 12 counts add nothing visible beyond that.
- **Possible change, not built:** replace the two-strike response with a response by number of strikes.
- The agent's expectation held.

### Limits

- A batter's level is set at his other counts, so the 0-strike and 2-strike versions partly describe the same thing: a wide or narrow gap between the two.
- R² weights each group by how many pitches it has. Two strikes leads with fewer pitches than 0 strikes.
- The effect on experiments 3 to 5 was not tested.

**Source:** `scripts/feature_verification/03_two_strike_response.py`, `outputs/tables/feature_verification/03_two_strike_response/`

### Why the batter's response does not count the league effect twice

Raised by the user: the league's count effect is already in the model, so does a batter's own response add it again?

- The batter's term is only his distance from the league effect. Judge at 1-2 in 2024: his own increase from 0-0 is +23.8, the league's is +26.9, and his term is −3.1. The model adds 26.9 − 3.1 = 23.8 once.
- Before they are pulled towards 0, these distances average to zero over the league (weighted by each batter's amount of data), so they cannot change the league's count effect.
- It is an individual calibration: with few pitches the term goes to 0 and the batter gets the league effect; with many he gets nearly his own.
- With separate responses at 0, 1 and 2 strikes, the possible overlap is with the batter's level. Fitting them together and pulling the responses towards 0 splits each difference between them instead of adding it twice. The gain of +0.46 was measured on unseen games with that setup.

### Agreed approach for the revised model

Accepted by the user:

> expected swing = batter's level that season + league count effect **of that season** + batter's own response at **0, 1 and 2 strikes** + location **(180 regions: 4 edges × 9 distance bands × 5 positions along the edge)** + **batter's own response at each of the 4 edges** + pitch type **(3 groups: fastball, breaking ball, offspeed; one value per group in each of the 36 location groups)**, plus the count × location correction

- The response by edge was added by the user after the checks of feature 04.
- Test the changes one at a time and then together on unseen games.
- Rerun experiments 3 to 5 once, on the combined version, after the bias simulations are redone. The present results stay as the baseline and the 7 reruns count in the Holm correction (16 in total).
- Verification of the remaining features comes first, since it may suggest other changes.

## 04. Location

The model gives every batter and season the same 36 values (4 edges × 9 distance bands), in points against 0–1 inch inside. The batter decides only which group a pitch falls into, through his zone height and batting side.

![League location values](../outputs/figures/feature_verification/04_location/league_values.png)

**Source:** `scripts/feature_verification/04_location_values_plot.py`, from `outputs/tables/feature_effects.csv`

### Design, written before running

Same pitches as the other features. The starting point for every comparison is the present model with its two-strike response and the count × edge × distance correction. R² is measured on unseen games, with 1,000 batter resamples.

| Check | Question | Method | Result that would count against the present form |
| --- | --- | --- | --- |
| A. Batter's own | Do batters have their own location habits? | A batter's deviation at each edge, distance (0–3, 3–9, over 9 inches) and both, beyond his level and the league's values. Half-to-half (career) and season-to-season correlation, at least 50 pitches on each side. R² gained by giving him his own response by edge, by distance, or by edge and distance, each pulled towards 0. Edge profiles shuffled among batters 1,000 times | Deviations repeat, his own responses gain R² (interval above 0) and another batter's do not |
| B. League by season | Are the league's 36 values steady? | Fit each season separately. Change from year to year for each group, spread between seasons beyond sampling error (Cochran's Q, Holm-corrected over 36), and R² lost with last season's values | Changes that are large next to the differences between groups |
| C. Form | Are 36 groups fine enough? | R² gained by correcting the model's remaining error by finer groups, learned on other games: exact distance (each band split in three), position along the edge (5 parts), corners (also outside on a second side, by 0–3 or over 3 inches), and a grid of 2-inch squares. Experiment 5's correction, which already has position along the edge, is shown next to them | Finer groups gain R², interval above 0 |

Agent's expectations: A repeats well and gains more than the count responses did (over 0.46 points). B is steady, with some drift at the high edge. In C corners gain most and exact distance little.

### Results

**A. Batters' own edges.** Deviations beyond the batter's level and the league's values (95% CI; 95% intervals of all gains below exclude 0):

| Edge | Half to half, career | Season to season | Spread of true habits, SD in points |
| --- | --- | --- | --- |
| Inside | 0.81 (0.79 to 0.83) | 0.62 (0.59 to 0.65) | 6.4 |
| Away | 0.73 (0.71 to 0.75) | 0.58 (0.55 to 0.62) | 3.8 |
| High | 0.87 (0.86 to 0.88) | 0.74 (0.71 to 0.76) | 7.3 |
| Low | 0.79 (0.77 to 0.81) | 0.70 (0.67 to 0.73) | 4.8 |

| Batter's own response added to the present model (R² 22.59%) | Gain in R², points |
| --- | --- |
| By edge, 4 values | +1.22 (1.14 to 1.31) |
| By distance only, 3 bands | +0.14 (0.12 to 0.16) |
| By edge and distance, 12 values | +1.34 (1.24 to 1.45) |
| Another batter's edge values | −1.33 on average, all 1,000 shuffles between −1.57 and −1.12 (p = 0.001) |

![Habits](../outputs/figures/feature_verification/04_location/A_batter_habits.png)
![Models](../outputs/figures/feature_verification/04_location/A_batter_models.png)

**B. League by season.**

- Correlation with the season before, across the 36 groups: 0.997 or higher (high almost by construction, as with count). A group moves 0.86 points a year on average and 3.5 at most. Groups range from −4.1% to 57.1%.
- Last season's values lose 0.05 points of R²; no location values would lose 13.8.
- Cochran's Q has Holm p < 0.05 in 28 of 36 groups. The spread between seasons beyond sampling error is 0 to 2.5 points, largest just above the zone.
- **Drift:** 0–1 inch high went from 50.6% in 2015 to 57.2% in 2023 and 55.6% in 2025. 0–1 inch away went from 48.4% to 45.9%.

![League by season](../outputs/figures/feature_verification/04_location/B_league_by_season.png)

**C. Form.** Gain in R² from finer groups, points:

| Finer groups | Gain |
| --- | --- |
| Exact distance within a band | +0.19 (0.18 to 0.19) |
| Corners | +0.96 (0.93 to 0.99) |
| Position along the edge | +1.51 (1.48 to 1.55) |
| 2-inch squares | +1.79 (1.74 to 1.83) |
| Experiment 5's correction (position along the edge by count) | +1.70 (1.65 to 1.74) |

![Form](../outputs/figures/feature_verification/04_location/C_form.png)

### Reading

- **A counts against the present form.** Batters have their own edges, and giving them four values gains four times as much as the two-strike response (+1.22 against +0.30). Distance adds little: a batter's habit is mostly about the side.
- **B:** last season's values do almost as well as this season's, but the high edge drifted by 5 to 7 points.
- **C counts against 36 groups** for experiments 3 and 4. Experiment 5 already has nearly all of what a 2-inch grid offers.
- **For the hypothesis:** experiments 4 and 5 compare pitches at the same edge with expected swings that ignore batters' own edges. If batters who chase at an edge get wrong calls there more or less often than others, their habit is mixed into the result. The direction and size were not tested.
- Against the agent's expectations: A and B as expected; in C position along the edge gained more than corners.

### Limits

- High and low depend on the recorded zone height. A batter whose recorded zone is too low would look like he chases high pitches, and a change in how zones are recorded would look like drift.
- A deviation is measured against the batter's own average, so a batter high at one edge tends to be low at others.
- Habits at an edge can include how he handles the pitch types thrown there.

**Source:** `scripts/feature_verification/04_location_batter.py`, `04_location_league.py`, `04_location_form.py`, `outputs/tables/feature_verification/04_location/`

### Additions to the revised model, not built

- **Agreed:** batter's own response at each of the 4 edges.
- **Agreed:** position along the edge, which splits the league's 36 location groups into 180. Values from small groups are pulled towards the 36-group model. It applies wherever an experiment uses location; the main result of experiment 3 stays with count only.

## 05. Pitch type

### Design, written before running

**Groups (the user's choice):** fastball (four-seam, sinker, cutter), breaking ball (slider, sweeper, slurve, curve, knuckle curve) and offspeed (changeup, splitter). Knuckleballs and unlabelled types, 0.4% of pitches, stay in a small group of their own, which gets no batter response.

Same pitches as the other features. The starting point is the present model with these groups in place of the 12 types, the two-strike response and the count × edge × distance correction. R² is on unseen games with 1,000 batter resamples.

| Check | Question | Method | Result that would count against the present form |
| --- | --- | --- | --- |
| A. Batter's own | Do batters have their own pitch-type habits? | Deviation by group beyond his level and the league's values: half-to-half and season-to-season correlation (50+ pitches on each side). R² gained by his own response by group, alone and on top of his own response by edge. Profiles shuffled among batters 1,000 times | Deviations repeat, his own responses gain R² (interval above 0) also after edges, and another batter's do not |
| B. League by season | Are the league's values steady? | Breaking and offspeed against fastball, fitted in each season: yearly change, Cochran's Q (Holm over 2), R² lost with last season's values | Changes that are large next to the gaps between groups |
| C. Form | Is one value per group enough? | R² with 12 types against 3 groups. R² gained by letting the group's effect differ by edge, by location group (36), by strikes, by count, and by count and edge | More detailed versions gain R², interval above 0 |
| D. Separation (the user's question) | Breaking and offspeed pitches are thrown outside the zone more in pitcher's counts to get a chase. How much of a raw gap is count, type or location? | Mix of groups and distance by count. Then split raw gaps in swing rate into the parts due to each input, from one regression in which all inputs are fitted together: pitcher's counts (0-1, 0-2, 1-2) against 0-0, and breaking and offspeed against fastball | None; descriptive |

Agent's expectations: A real but smaller than edges (under 1.22 points), and smaller again after edges. B steady. C: 3 groups lose under 0.05 points against 12 types, and group by location gains most. D: pitches in pitcher's counts are further outside, which hides part of the count effect.

### Results

**A. Batters' own pitch-type habits** (95% CI):

| Group | Half to half, career | Season to season | Spread of true habits, SD in points |
| --- | --- | --- | --- |
| Fastball | 0.66 (0.63 to 0.68) | 0.57 (0.54 to 0.60) | 2.5 |
| Breaking ball | 0.66 (0.63 to 0.68) | 0.54 (0.51 to 0.58) | 3.4 |
| Offspeed | 0.54 (0.50 to 0.58) | 0.39 (0.35 to 0.44) | 3.4 |

| Batter's own response added (R² of the starting point 22.41%) | Gain in R², points |
| --- | --- |
| By pitch group | +0.36 (0.32 to 0.40) |
| By edge | +1.23 (1.14 to 1.32) |
| By pitch group, on top of edge | +0.16 (0.14 to 0.18) |
| Another batter's pitch-group values | −0.47 on average, all 1,000 shuffles between −0.57 and −0.38 (p = 0.001) |

![Habits](../outputs/figures/feature_verification/05_pitch_type/A_batter_habits.png)

**B. League by season**, points above a fastball:

| Group | Pooled | 2015 | 2025 | Lowest and highest season | Average yearly change | Cochran's Q, Holm p |
| --- | --- | --- | --- | --- | --- | --- |
| Breaking ball | +8.8 | +8.9 | +9.4 | 7.7 and 9.9 | 0.71 | 0.0002 |
| Offspeed | +11.2 | +13.1 | +11.5 | 10.1 and 13.1 | 0.78 | < 0.0001 |

Last season's values lose 0.01 points of R²; no pitch-type values would lose 1.13. Sweepers went from 0.1% to 8.5% of these pitches, but they stay inside the breaking-ball group.

![League by season](../outputs/figures/feature_verification/05_pitch_type/B_league_by_season.png)

**C. Form.** Change in R² against three groups with one value each, points:

| Form | Gain |
| --- | --- |
| 12 types, one value each | +0.19 (0.17 to 0.20) |
| Group by strikes | +0.09 (0.08 to 0.10) |
| Group by count | +0.10 (0.08 to 0.11) |
| Group by edge | +1.21 (1.16 to 1.26) |
| Group by count and edge | +1.50 (1.44 to 1.55) |
| Group by location (36) | +1.61 (1.55 to 1.66) |

Actual minus expected swing rate with one value per group, points:

| Group | Inside | Away | High | Low | 0 strikes | 1 strike | 2 strikes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Fastball | +2.6 | −0.5 | +3.5 | −8.2 | +1.2 | −0.4 | −1.7 |
| Breaking ball | −5.8 | −1.3 | −18.9 | +5.2 | −2.2 | +0.5 | +1.9 |
| Offspeed | −8.5 | +4.2 | −20.2 | −0.4 | −1.1 | +0.2 | +0.6 |

![Form](../outputs/figures/feature_verification/05_pitch_type/C_form.png)

**D. Separation.** Breaking and offspeed pitches are 39.8% of out-of-zone pitches at 0-0, 50.1% at 0-1, 55.4% at 0-2 and 56.7% at 1-2. The average pitch is 5.7 inches outside at 0-0 and 8.4 at 0-2. Raw gaps in swing rate, split by input (points):

| Comparison | Raw gap | Count | Pitch type | Location | Speed, hand, fouls | Batters and rest |
| --- | --- | --- | --- | --- | --- | --- |
| Pitcher's counts against 0-0 | +18.4 | +20.8 | +1.4 | −4.2 | +0.3 | +0.2 |
| Breaking ball against fastball | +6.6 | +2.6 | +8.7 | −4.5 | −0.4 | +0.2 |
| Offspeed against fastball | +10.4 | +3.2 | +11.2 | −3.5 | −0.5 | +0.0 |

![Separation](../outputs/figures/feature_verification/05_pitch_type/D_separation.png)

### Reading

- **A counts against the present form, by a small margin.** Habits by pitch group repeat, but more than half of their gain overlaps with the batter's own edges (0.36 alone, 0.16 after edges).
- **B:** the league's values differ between seasons by more than sampling error, but last season's do almost as well.
- **C counts against one value per group.** Batters swing far less at breaking and offspeed pitches above the zone than the model expects, and more at breaking balls below it. Three groups lose 0.19 points against 12 types; letting the three groups differ by location gains 1.61.
- **D:** the count part is not pitch selection in disguise. Selection by type adds 1.4 points to the raw gap of pitcher's counts, and throwing further outside hides 4.2.
- Against the agent's expectations: A and the form that gains most as expected. The loss from using three groups was larger than expected (0.19, not under 0.05).

### Limits

- The split in D assumes that effects add up. By count this nearly holds (+0.10 in C); by edge it does not.
- The pitcher's intent is not recorded. If breaking balls in pitcher's counts are better disguised or break more than the same pitch type at 0-0, that difference goes into the count effect.
- High breaking and offspeed pitches are few and often mistakes, which may be why batters leave them.

**Source:** `scripts/feature_verification/05_pitch_type_batter.py`, `05_pitch_type_league.py`, `05_pitch_type_form.py`, `outputs/tables/feature_verification/05_pitch_type/`

### Additions to the revised model, not built

- **Agreed:** three pitch groups in place of 12 types (chosen by the user).
- **Agreed:** the league's pitch-group value differs by location group (36).
- **Not added:** the batter's own response by pitch group. The agent recommended leaving it out (0.16 points after edges) and the user added only the location part.

## 06. Speed

### Design, written before running

**Question (the user's):** with every other effect removed, how much does speed itself change chasing? The user expects speed to be mostly a matter of pitch type.

Same pitches as the other features, in the three pitch groups. Each pitch is matched to its pitcher, pitch type (the 12 original types) and season. Pitcher-type-seasons with under 30 pitches are left out, as are pitches over 6 mph from that average (mostly mislabelled types or position players). All steps use the same pitches.

The effect is the change in swing rate per extra 1 mph, from a linear regression, over all pitches and by pitch group:

| Step | Held equal | What it removes |
| --- | --- | --- |
| 1. Raw | Nothing | |
| 2. Pitch type | 12 types | Pitch type posing as speed |
| 3. Model | Step 2, batter's level by season, batter by edge, batter by strikes, count by season, location (180) by count, pitch group by location (36), same hand, extra fouls | Who bats, when and where |
| 4. Same pitcher | Step 3, and pitcher × pitch type × season | Differences between pitchers: a pitch is compared only with the same pitcher's same pitch that season |

- Step 4 is the answer to the question. It is also estimated by edge, and in 1-mph bins to show the shape.
- 95% intervals come from standard errors clustered by pitcher and by batter.
- **Check of the method:** the same code on simulated swings with a known effect of 0.30 points per mph and pitchers whose own level rises with their speed. Step 4 should return 0.30 and step 3 should not.
- This replaces the checks by batter and by season for this feature.

Agent's expectations: most of the change comes at step 2. Step 4 is positive, under 0.5 points per mph, and largest for high fastballs.

### Results

3,304,428 of 3,473,195 pitches used. Points of swing rate per extra 1 mph (95% CI):

| Step | All | Fastball | Breaking ball | Offspeed |
| --- | --- | --- | --- | --- |
| 1. Raw | −0.36 (−0.41 to −0.32) | +0.13 (0.05 to 0.21) | +0.79 (0.70 to 0.87) | −0.11 (−0.25 to 0.03) |
| 2. Pitch type | +0.52 (0.46 to 0.58) | +0.57 (0.48 to 0.65) | +0.78 (0.67 to 0.88) | −0.14 (−0.28 to 0.00) |
| 3. Model | +0.20 (0.15 to 0.25) | +0.09 (0.01 to 0.16) | +0.54 (0.46 to 0.62) | −0.22 (−0.32 to −0.12) |
| 4. Same pitcher | +0.37 (0.31 to 0.43) | −0.43 (−0.50 to −0.35) | +1.61 (1.51 to 1.70) | −0.23 (−0.34 to −0.11) |

Step 4 by edge:

| Group | Inside | Away | High | Low |
| --- | --- | --- | --- | --- |
| Fastball | −0.43 | −0.63 | +0.67 | −1.21 |
| Breaking ball | +2.38 | +1.79 | +1.22 | +1.22 |
| Offspeed | +0.31 | −0.36 | −0.35 | −0.21 |

- **Shape:** not straight. A breaking ball about 3 mph below the pitcher's average is chased 6.1 points less, and one 3 mph above 2.0 points more. Fastballs are flat below the average and fall 2.7 points at 3 mph above it. Offspeed pitches are chased less on both sides (−1.3 and −3.9).
- **Typical size:** a pitcher's speed for one pitch type varies by 1.2 to 1.5 mph (SD).
- **Check on simulated swings**, true effect 0.30: step 4 gives 0.31 overall and 0.28 to 0.34 by group. Steps 1 to 3 give 1.09 to 1.29.

![Speed](../outputs/figures/feature_verification/06_speed/speed_effect.png)

### Reading

- **The raw pattern is mostly pitch type**, as the user expected: for all pitches together, the largest change comes when pitch type is held equal, and the sign flips.
- **Speed still has its own relation to chasing**, in opposite directions by group. One curve for all pitches averages them, which is one reason speed looks almost useless in the present model (0.02 points of R²).
- Against the agent's expectations: the overall number fits (positive, under 0.5), but the groups do not. Fastballs and offspeed are negative, and breaking balls, not high fastballs, react most. High fastballs are the only fastballs chased more when faster.

### Limits

- **Movement is not held equal.** A harder breaking ball usually breaks differently, and some pitchers throw two breaking balls under one label. Part of the breaking-ball effect may be shape and not speed.
- Location groups are regions, not exact spots: a harder pitch may miss closer to or further from the zone within a region.
- Score, runners and fatigue are not held equal.
- Radar differences between parks are not removed.
- The R² of a different speed term was not measured.

**Source:** `scripts/feature_verification/06_speed.py`, `outputs/tables/feature_verification/06_speed/`

### Change to the revised model, not built

**Agreed:** speed is removed from the revised model (the user's decision). Removing the present curve costs 0.02 points of R². The agent's proposal, speed against the pitcher's own average by pitch group and edge, was not taken up.

## 07. Same-handedness

The user first removed this input without checks, then asked for the comparison below. In the present model batters chase 1.2 points more (1.0 to 1.4) against a pitcher of the same hand, and removing the input costs 0.01 points of R² (`outputs/tables/feature_effects.csv`, `feature_importance.csv`).

### Design, written before running

**Question (the user's):** does the same batter chase differently depending on the pitcher's hand?

Same pitches as the other features, in the three pitch groups. Same hand means the pitcher throws with the hand on the side the batter bats from.

| Check | Method |
| --- | --- |
| A. Same batter, league average | Change in swing rate against same-handed pitchers: raw; within batter, season and batting side; then also with batter by edge, batter by strikes, count by season, location (180) by count, pitch group by location (36) and extra fouls held equal. For right- and left-handed batting sides separately and their plain average. Also by pitch group and edge |
| B. Batter's own gap | Each batter's gap with the same controls. Half-to-half and season-to-season correlation and spread of true gaps, at least 50 pitches against each hand on both sides. 1,000 batter resamples |
| C. Accuracy | Gain in R² on unseen games from (1) the batter's own gap on top of his own edges, and (2) letting the league's hand effect differ by pitch group and edge, or by pitch group and location (36), on top of pitch group by location |

- **Why both sides are averaged:** right-handed batters meet right-handed pitchers as "same hand", left-handed batters meet left-handed ones. If right-handed pitchers as a group draw more chases for any other reason, it raises one gap and lowers the other by the same amount, so the average removes it.
- 95% intervals in A come from standard errors clustered by pitcher and batter; in C from 1,000 batter resamples.
- **Check of the method for B:** simulated swings with true gaps of 1.2 points on average and an SD of 3.0 between batters.

Agent's expectations: the average stays near 1 point; the gap differs by pitch group and edge, largest for breaking balls away. Batters' own gaps repeat weakly (under 0.4 between seasons) and gain under 0.1 points of R².

### Results

**Actual swing rates** (also asked for by the user; nothing held equal):

| Batting side | Against left-handed pitchers | Against right-handed pitchers | Same minus opposite |
| --- | --- | --- | --- |
| Left | 27.4% (260,616 pitches) | 26.7% (1,200,508) | +0.75 |
| Right | 28.2% (681,286) | 29.1% (1,317,075) | +0.98 |

**A. Same batter.** Same minus opposite hand, points (95% CI):

| Held equal | Left side | Right side | Average of both |
| --- | --- | --- | --- |
| Nothing | +0.75 (0.13 to 1.37) | +0.98 (0.49 to 1.48) | +0.87 (0.48 to 1.25) |
| Same batter and season | +0.88 (0.35 to 1.41) | +0.95 (0.53 to 1.37) | +0.91 (0.63 to 1.20) |
| And count, location, pitch group | +2.04 (1.52 to 2.56) | +2.57 (2.14 to 2.99) | +2.30 (1.99 to 2.61) |

With everything held equal, by pitch group and edge (average of both sides):

| Group | All | Inside | Away | High | Low |
| --- | --- | --- | --- | --- | --- |
| Fastball | +1.9 (1.5 to 2.3) | +19.2 (17.8 to 20.7) | −8.0 (−9.1 to −6.9) | +0.1 (−0.4 to 0.6) | −1.1 (−1.7 to −0.5) |
| Breaking ball | +3.7 (3.2 to 4.2) | −23.5 (−24.8 to −22.2) | +20.2 (19.2 to 21.2) | −1.4 (−2.1 to −0.7) | +0.1 (−0.5 to 0.7) |
| Offspeed | +0.1 (−0.6 to 0.9) | +31.2 (29.4 to 33.0) | −20.1 (−22.0 to −18.3) | −0.2 (−1.9 to 1.5) | −0.5 (−1.4 to 0.4) |

![Same hand](../outputs/figures/feature_verification/07_same_hand/same_hand.png)

**B. Batters' own gaps.**

- Correlation 0.27 (0.23 to 0.32) between career halves and 0.18 (0.13 to 0.22) between seasons.
- Spread of true gaps: SD 2.4 points (2.1 to 2.6) from halves. Of 1,182 batters, the middle 90% have shrunk gaps from −0.2 to +4.9 points.
- On simulated swings with a true SD of 3.0 the method gives 3.0.

**C. Accuracy.** Gain in R², points:

| Added | On top of | Gain |
| --- | --- | --- |
| Batter's own gap | Own edges | +0.02 (0.02 to 0.03) |
| League hand effect by pitch group and edge | Pitch group by location | +1.42 (1.36 to 1.48) |
| League hand effect by pitch group and location (36) | Pitch group by location | +1.65 (1.58 to 1.72) |

### Reading

- **Overall the pitcher's hand changes chasing little**, by 1 to 2 points.
- **That average hides opposite effects of 8 to 31 points** on inside and away pitches, which look alike for left- and right-handed batting sides. Against a same-handed pitcher, batters chase breaking balls away and fastballs and offspeed pitches inside far more. High and low pitches differ by at most 1.4 points.
- The one-number input of the present model misses this, which is why removing it costs only 0.01 points.
- Batters' own gaps exist but add almost nothing to accuracy.
- Against the agent's expectations: the average with everything held equal was larger than about 1 point, breaking balls away were not the largest gap (offspeed inside was), and B was as expected.

### Limits

- The pitcher's hand stands in for how the pitch moves towards or away from the batter. Movement itself was not tested.
- Pitchers choose pitches by matchup: a pitch type rarely thrown to one side may be a mistake there, or come from a different kind of pitcher.
- Switch hitters almost always bat from the opposite side, so they add little.

**Source:** `scripts/feature_verification/07_same_hand_league.py`, `07_same_hand_batter.py`, `07_same_hand_plot.py`, `outputs/tables/feature_verification/07_same_hand/`

### Change to the revised model, not built

**Agreed:** same-handedness is removed from the revised model (the user's decision, after seeing these results). The agent's proposal, letting the league's pitch-group value differ by location group and by same or opposite hand (+1.65 points of R²), was not taken up. The revised model therefore expects the same swing rate against both pitcher hands at the same location and pitch group.

## 08. Extra two-strike fouls

**Removed from the revised model without checks (the user's decision, on the agent's recommendation).** In the present model batters chase 1.5, 3.1 and 4.8 points more after 1, 2 and 3 or more fouls with two strikes, and removing the input costs 0.01 points of R² (`outputs/tables/feature_effects.csv`, `feature_importance.csv`).

- **Reason:** a foul is a swing. If a wrong call makes batters swing more, it also makes more fouls, and a model that raises its expectation for them would hide part of the effect.
- **Cost:** plate appearances in which the batter was already swinging more are no longer adjusted for.

All features are decided. The revised model is specified in [PLAN.md](PLAN.md), amendment 6. It is built and gains 2.79 points of R² over the old one; results are in the [README](../README.md#revised-model-of-expected-swings).
