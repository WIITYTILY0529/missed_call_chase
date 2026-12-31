# Missed Call Chase

Tests whether batters swing more often at out-of-zone pitches after an incorrect umpire call earlier in the same plate appearance (PA).

**Key result:** TBD. No analysis has been run yet.

## Research question

With count, pitch and batter held equal, does an earlier incorrect call change the chance that the batter swings at a later out-of-zone pitch in the same PA?

## Data

| Input | Source | Location |
| --- | --- | --- |
| Statcast pitch-by-pitch Parquet | Baseball Savant | not included; the archive layout is `YYYY/MM/statcast_YYYY_MM.parquet` |

Planned scope: regular seasons 2015–2025. Raw data is not redistributed; follow each source's terms of use.

## Method

Planned, not yet run. The full plan, fixed before looking at any result, is in [docs/PLAN.md](docs/PLAN.md).

1. **Count check:** swing rate on out-of-zone pitches at each of the 12 counts, raw and adjusted, and whether the counts are balanced between the comparison groups.
2. **Test A:** later out-of-zone pitches after a called strike 1–3 inches outside the zone, against those after a called strike 1–3 inches inside it.
3. **Test B:** later out-of-zone pitches after a called ball 1–3 inches inside the zone, against those after a called ball 1–3 inches outside it.

Tests A and B use a linear probability model of swinging, with batter-season effects and controls for count, pitch location, pitch type, speed, platoon side and pitch number.

## Results

TBD

## Reproduce

Requires Python 3.12 on Windows (PowerShell). Only the environment setup exists so far:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-windows.lock.txt
```

Analysis commands and expected outputs: TBD

## Repository layout

- `docs/`: analysis plan
- `scripts/`: analysis code (empty so far)
- `tests/`: checks (empty so far)
- `data/raw/`, `data/reference/`: small inputs that are not Statcast (empty so far)
- `outputs/`: generated results (empty so far)

Git does not track empty folders, so a fresh clone has only `docs/`.

## Code map

TBD

## Limitations

- Incorrect and correct calls differ in where the earlier pitch was, and that location may itself affect later swings.
- The Statcast `umpire` column is empty in the seasons checked (2015, 2019 and 2025), so umpires are not controlled for.

## References

TBD

## License

TBD
