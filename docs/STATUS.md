# Status

Updated 2026-12-31. History is in [PROGRESS_LOG.md](PROGRESS_LOG.md); the method is in [PLAN.md](PLAN.md).

| Step | State |
| --- | --- |
| Labelled pitch tables, 2015–2025 | Done |
| Count check, pooled and by season | Done |
| Batter check (added by the user) | Done |
| Tests A and B, placebo, robustness | Not run; waiting for the user's OK |

## What is known

- Count changes chase rate, in every season, so the count control stays in Tests A and B.
- The count effect does not come from which batters reach each count. Its size does differ between batters.
- Numbers and their source files are in the [README](../README.md#results).

## Decisions for the user before Tests A and B

1. Use only plate appearances with exactly one close call? The balance table assumes yes.
2. Add calls missed by more than 3 inches as a secondary check?
3. What to do with "correct call" plate appearances that also had an earlier call missed by less than 1 inch or more than 3 inches? The current rule does not count those as close calls, so they stay in the comparison group. How many there are has not been counted.
