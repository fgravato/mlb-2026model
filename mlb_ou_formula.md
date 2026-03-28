# MLB Over/Under Run Total Formula
**Version 1.0 — March 27, 2026**

---

## Overview

An independent MLB game total (O/U) projection model built from:
- FanGraphs pitcher xFIP + SIERA
- FanGraphs team wRC+
- Ballpark run factors
- Weather adjustments (temperature + wind)
- Early season confidence discount

Designed to generate edge vs Vegas lines, particularly early in the season
when books are slow to price weak offenses and elite pitching matchups.

---

## Core Formula
```
Projected Total = Runs(Team A) + Runs(Team B)

Runs(Team) = BASE × OFFENSE × PITCHING × PARK × WEATHER

BASE     = 4.5   (MLB average runs per team per game)
OFFENSE  = team wRC+ / 100
PITCHING = 4.00 / ((xFIP × 0.4) + (SIERA × 0.6))
PARK     = ballpark run factor
WEATHER  = combined temperature + wind multiplier
```

---

## Component Tables

### 1. Offense — wRC+ Factor
| wRC+ Range | Factor | Label |
|------------|--------|-------|
| 150+       | 1.50   | Elite |
| 120–149    | 1.20   | Above Average |
| 100–119    | 1.00   | League Average |
| 80–99      | 0.80   | Below Average |
| 50–79      | 0.50   | Poor |
| 0–49       | 0.20   | Historically Bad |

> **Data source:** FanGraphs Team Batting Leaderboard → Advanced → wRC+
> **Early season note:** Stabilizes after ~150 PA (~6 weeks). Apply confidence
> discount until then.

---

### 2. Pitching — Blended xFIP/SIERA Suppression
```
Blended = (xFIP × 0.4) + (SIERA × 0.6)
Suppression multiplier = 4.00 / Blended
```

| Blended ERA Estimator | Multiplier | Label |
|-----------------------|------------|-------|
| 2.45–3.00             | 1.33–1.63  | Elite (massive suppression) |
| 3.00–3.50             | 1.14–1.33  | Good |
| 3.50–4.00             | 1.00–1.14  | Average |
| 4.00–4.50             | 0.89–1.00  | Below Average |
| 4.50–5.00             | 0.80–0.89  | Poor |

> **Data source:** FanGraphs Player Pitching → Dashboard → xFIP + SIERA
> **Weight rationale:** SIERA weighted higher (0.6) as it accounts for
> strikeout/walk interaction and batted ball quality — more predictive
> than xFIP alone.

---

### 3. Park Factor
| Ballpark | Team | Factor | Notes |
|----------|------|--------|-------|
| Coors Field | COL | 1.15 | Extreme hitter park |
| Great American | CIN | 1.08 | Hitter friendly |
| Fenway Park | BOS | 1.05 | Green Monster effect |
| Wrigley Field | CHC | 1.04 | Wind-dependent |
| Dodger Stadium | LAD | 1.02 | Slight hitter lean |
| Truist Park | ATL | 1.00 | Neutral |
| Rogers Centre | TOR | 1.01 | Roof = neutral |
| Petco Park | SD | 0.94 | Pitcher friendly |
| T-Mobile Park | SEA | 0.95 | Pitcher friendly |
| Oracle Park | SFG | 0.93 | Strong pitcher park |
| Roofed (closed) | — | 1.00 | Ignore weather |

> **Note:** All domed/roofed games with roof closed → park factor 1.00,
> weather factor 1.00 (neutral).

---

### 4. Weather Factor (Outdoor Games Only)

#### Temperature Adjustment
| Temperature | Adjustment |
|-------------|-----------|
| 90°F+       | +0.10 |
| 75–89°F     | +0.05 |
| 60–74°F     | 0.00 (neutral) |
| 50–59°F     | -0.05 |
| Below 50°F  | -0.10 |

#### Wind Adjustment
| Wind Condition | Adjustment |
|----------------|-----------|
| Blowing out 10+ mph | +0.15 |
| Blowing out 5–9 mph | +0.08 |
| Calm / crosswind    | 0.00 |
| Blowing in 5–9 mph  | -0.08 |
| Blowing in 10+ mph  | -0.15 |
```
Combined Weather Factor = 1.00 + temp_adj + wind_adj

Example: 78°F, 12mph blowing out → 1.00 + 0.05 + 0.15 = 1.20
Example: 48°F, 10mph blowing in  → 1.00 - 0.10 - 0.15 = 0.75
Roofed game                       → 1.00 (always)
```

> **Data source:** PropFinder → Ballpark Weather tab

---

## Early Season Confidence Discount
```
Games 1–15:   × 0.90  (very small wRC+ sample, high variance)
Games 16–40:  × 0.95  (stabilizing)
Games 41+:    × 1.00  (full confidence)
```

Apply this multiplier to the final projected total before comparing to line.

---

## O/U Decision Rule
```
Gap = Projected Total - Vegas Line

Gap < -1.5   → STRONG UNDER  ⬇⬇
Gap -1.5 to -0.5 → UNDER     ⬇
Gap -0.5 to +0.5 → NO BET    —
Gap +0.5 to +1.5 → OVER      ⬆
Gap > +1.5   → STRONG OVER   ⬆⬆
```

---

## Worked Example — NYY @ SF (March 27, 2026)

**Inputs:**
| | NYY Batting | SFG Batting |
|--|------------|------------|
| wRC+ | 102 | ~85 |
| Opp SP xFIP | Ray 4.29 | Schlittler 3.77 |
| Opp SP SIERA | Ray 4.17 | Schlittler 3.84 |
| Park | Oracle 0.93 | Oracle 0.93 |
| Weather | 62°F, calm → 0.97 | 62°F, calm → 0.97 |

**Calculation:**
```
Blended (Ray)        = (4.29×0.4) + (4.17×0.6) = 4.22 → suppression 0.948
Blended (Schlittler) = (3.77×0.4) + (3.84×0.6) = 3.81 → suppression 1.050

NYY runs = 4.5 × 1.02 × 0.948 × 0.93 × 0.97 = 1.96
SFG runs = 4.5 × 0.85 × 1.050 × 0.93 × 0.97 = 1.72

Projected Total = 1.96 + 1.72 = 3.68
Early discount  = 3.68 × 0.90 = 3.31

Vegas Line = 7.5
Gap = 3.31 - 7.5 = -4.19 → STRONG UNDER ⬇⬇
Actual Result = 3-0 (3 total runs) ✓
```

---

## Data Sources

| Data Point | Source | Where to Find |
|-----------|--------|---------------|
| xFIP | FanGraphs | Player → Pitching → Dashboard |
| SIERA | FanGraphs | Player → Pitching → Dashboard |
| wRC+ | FanGraphs | Teams → Batting → Advanced |
| HR/FB%, FB% | FanGraphs / PropFinder | Pitcher splits |
| Confirmed Lineups | PropFinder | HR Matchups tab |
| Ballpark Weather | PropFinder | Ballpark Weather tab |
| Park Factors | FanGraphs | Guts! page |

---

## Known Limitations (v1.0)

- **Bullpen not modeled** — starter exits handled poorly; bullpen ERA/xFIP
  should be blended based on expected innings pitched
- **No platoon splits** — LHP vs LHB/RHB adjustments not yet applied
- **No umpire factor** — home plate umpire zone tendencies measurably
  affect K%, BB%, and run totals
- **Small wRC+ sample early season** — mitigated by confidence discount
  but remains the biggest source of error in March/April
- **Pitcher injury/fatigue not modeled** — days rest, pitch count limits,
  recent velocity trends not captured

---

## Version History

| Version | Date | Notes |
|---------|------|-------|
| 1.0 | 2026-03-27 | Initial formula — xFIP/SIERA + wRC+ + park + weather |
| 1.1 | TBD | Add bullpen blending |
| 1.2 | TBD | Add platoon splits |
| 1.3 | TBD | Add umpire factor |
| 2.0 | TBD | Full Python automation with FanGraphs browser extension |

---

## Today's Results (March 27, 2026)

| Game | Vegas O/U | Our Projection | Actual | Result |
|------|-----------|---------------|--------|--------|
| NYY @ SF | 7.5 | 3.31 | 3 | ✅ UNDER |
| COL @ MIA | 7.5 | ~4.0 | 3 | ✅ UNDER |
| ATH @ TOR | 8.5 | ~5.5 | 5 | ✅ UNDER |
| KC @ ATL | 7.5 | ~3.0 | 6 | ❌ (Sale outlier) |

**Record: 3-1 (75%) on completed games**