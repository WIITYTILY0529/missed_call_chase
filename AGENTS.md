# AGENTS.md

What is specific to `01_Research/24_Missed_Call_Chase/`. The workspace and category rules (`Baseball/AGENTS.md`, `01_Research/AGENTS.md`) apply too.

- `docs/PLAN.md` holds the method, written before any result was seen. Change it only when the user asks.
- Run the count check first, show the user the result and wait for their OK before running Tests A and B. The count check must not show swing rates split by incorrect and correct calls.
- Use regular seasons 2015–2025 only; the user excluded 2026.
- Statcast zone and location columns (`sz_top`, `sz_bot`, `plate_x`, `plate_z`) are in feet; the plan's distances are in inches.
- Checks: after a change, run an import check and the smallest run that exercises the change.
