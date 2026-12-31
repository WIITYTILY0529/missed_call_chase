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
