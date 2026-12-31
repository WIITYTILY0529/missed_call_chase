# Progress log

Newest first.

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
