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
