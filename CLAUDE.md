# CLAUDE.md

## Project Overview

MLB Over/Under Run Total Prediction Model (v1.0). Projects game totals to identify betting edges against Vegas lines using pitcher analytics, team offense metrics, park factors, and weather data. Designed for early-season value when books misprice weak offenses and elite pitching matchups.

**Author:** Frankie Gravato
**Started:** March 27, 2026

## Repository Structure

```
mlb-2026model/
├── mlb_ou_model.py       # Main executable model (single-file Python script)
├── mlb_ou_formula.md     # Complete formula specification and documentation
├── MLB-OverUnder.md      # Duplicate of formula documentation
└── CLAUDE.md             # This file
```

This is a small, focused repo with a single Python script and supporting markdown docs. There are no subdirectories, tests, or CI pipelines.

## Tech Stack

- **Language:** Python 3 (no external dependencies — stdlib only)
- **No package manager** — no requirements.txt, setup.py, or pyproject.toml
- **No build step** — run directly with `python3 mlb_ou_model.py`
- **No test framework** — validation is done manually against actual game results

## Running the Model

```bash
python3 mlb_ou_model.py
```

This executes the `__main__` block which runs projections for the day's games and prints formatted results to stdout. There are no CLI arguments — game data is hardcoded in the script.

## Core Formula

```
Projected Total = Runs(Away) + Runs(Home)
Runs(Team) = 4.5 × (wRC+ / 100) × (4.00 / Blended_ERA) × Park_Factor × Weather_Factor
Blended_ERA = (xFIP × 0.40) + (SIERA × 0.60)
Final = Projected Total × Early_Season_Confidence_Discount
```

Key constants are defined at the top of `mlb_ou_model.py` (lines 18-21).

## Code Architecture

The script follows a linear, functional structure:

1. **Constants** (lines 18-21) — league averages, blend weights
2. **Park factors** (lines 28-59) — dictionary of 29 team abbreviations to float multipliers
3. **Roofed parks** (line 62) — set of teams with retractable/domed stadiums
4. **Weather functions** (lines 69-104) — `temperature_adjustment()`, `wind_adjustment()`, `weather_factor()`
5. **Confidence discount** (lines 111-119) — early-season sample size adjustment
6. **Core calculations** (lines 126-141) — `blended_estimator()`, `pitcher_suppression()`, `expected_runs()`
7. **Decision engine** (lines 148-160) — `ou_decision()` maps projection gap to bet recommendation
8. **Main game function** (lines 167-214) — `project_game()` ties everything together, prints output
9. **Daily games** (lines 221-310) — hardcoded game entries for the current day

## Data Sources

| Metric | Source |
|--------|--------|
| xFIP, SIERA | FanGraphs Player Pitching Dashboard |
| wRC+ | FanGraphs Team Batting Advanced |
| Park Factors | FanGraphs Guts! page (maintained manually in code) |
| Weather | PropFinder Ballpark Weather tab |
| Lineups | PropFinder HR Matchups tab |

All data is entered manually into `project_game()` calls — there is no automated data fetching.

## Team Abbreviation Convention

Uses standard 3-letter MLB abbreviations: NYY, SFG, LAD, COL, MIA, ATL, KCR, TOR, ATH, HOU, LAA, SDP, DET, SEA, CLE, ARI, BOS, CHC, PHI, STL, MIL, PIT, WSN, MIN, NYM, BAL, CHW, CIN, TBR, TEX.

## Key Conventions

- **No external dependencies.** Do not add pip packages unless absolutely necessary and discussed with the author.
- **Single-file model.** Keep the core model in `mlb_ou_model.py`. Do not split into modules without good reason.
- **Manual data entry.** Game data is hardcoded in `__main__`. Each day's games are entered as `project_game()` calls.
- **Park factors are static.** Updated manually; values come from FanGraphs.
- **Roofed parks bypass weather.** Any team in `ROOFED_PARKS` with `roof_closed=True` gets weather factor 1.00.
- **SIERA weighted higher than xFIP** (60/40) because it accounts for strikeout/walk interaction and batted ball quality.
- **Decision thresholds** are fixed at 0.5 and 1.5 run gaps from the Vegas line.

## Planned Roadmap

| Version | Feature |
|---------|---------|
| v1.1 | Bullpen blending (blend starter + bullpen ERA by expected IP) |
| v1.2 | Platoon splits (LHP vs LHB/RHB adjustments) |
| v1.3 | Umpire zone tendency factor |
| v2.0 | Full automation with FanGraphs browser extension for data fetching |

## Known Limitations

- Bullpen impact not modeled (starter-only projections)
- No left/right-handed pitcher platoon splits
- No umpire zone tendency factor
- Small early-season sample sizes for wRC+ (mitigated by confidence discount)
- No pitcher fatigue/injury/days-rest adjustment
- `MLB-OverUnder.md` is a duplicate of `mlb_ou_formula.md` (should be consolidated)

## Git Conventions

- Single initial commit; no established commit message convention yet
- Main branch: `main`
- No CI/CD, no pre-commit hooks, no linting configured
