# Feature verification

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
