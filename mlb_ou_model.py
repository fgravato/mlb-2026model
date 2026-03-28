#!/usr/bin/env python3
"""
MLB Over/Under Run Total Model
Version 1.0 — March 27, 2026

Formula documented in: mlb_ou_formula.md

Data sources:
  - FanGraphs: xFIP, SIERA (pitchers), wRC+ (teams)
  - PropFinder: Ballpark Weather, Confirmed Lineups
  - Manual: Park Factors
"""

# ─────────────────────────────────────────────
# CONSTANTS
# ─────────────────────────────────────────────

LEAGUE_AVG_RUNS = 4.5       # MLB avg runs per team per game
BASELINE_ERA    = 4.00      # Baseline for pitcher suppression calc
XFIP_WEIGHT     = 0.40      # xFIP blend weight
SIERA_WEIGHT    = 0.60      # SIERA blend weight (more predictive)


# ─────────────────────────────────────────────
# PARK FACTORS
# ─────────────────────────────────────────────

PARK_FACTORS = {
    "COL": 1.15,   # Coors Field
    "CIN": 1.08,   # Great American Ball Park
    "BOS": 1.05,   # Fenway Park
    "CHC": 1.04,   # Wrigley Field
    "LAD": 1.02,   # Dodger Stadium
    "TOR": 1.01,   # Rogers Centre
    "ATL": 1.00,   # Truist Park
    "NYY": 1.00,   # Yankee Stadium
    "PHI": 1.00,   # Citizens Bank Park
    "STL": 1.00,   # Busch Stadium
    "MIL": 0.99,   # American Family Field
    "PIT": 0.98,   # PNC Park
    "WSN": 0.98,   # Nationals Park
    "MIN": 0.98,   # Target Field
    "DET": 0.97,   # Comerica Park
    "ARI": 0.97,   # Chase Field
    "HOU": 0.97,   # Minute Maid Park (roof)
    "MIA": 0.97,   # loanDepot park (roof)
    "LAA": 0.96,   # Angel Stadium
    "TEX": 0.96,   # Globe Life Field (roof)
    "KCR": 0.96,   # Kauffman Stadium
    "CLE": 0.96,   # Progressive Field
    "NYM": 0.96,   # Citi Field
    "BAL": 0.96,   # Camden Yards
    "CHW": 0.96,   # Guaranteed Rate Field
    "ATH": 0.95,   # Oakland Coliseum / Sacramento
    "SFG": 0.93,   # Oracle Park
    "SEA": 0.95,   # T-Mobile Park (roof)
    "SDP": 0.94,   # Petco Park
    "TBR": 0.94,   # Tropicana Field (roof)
}

# Teams with retractable roofs — weather neutral when closed
ROOFED_PARKS = {"TOR", "HOU", "MIA", "TEX", "SEA", "ARI", "ATH", "TBR", "MIL"}


# ─────────────────────────────────────────────
# WEATHER FACTOR
# ─────────────────────────────────────────────

def temperature_adjustment(temp_f):
    """Returns run adjustment based on temperature."""
    if temp_f >= 90:   return +0.10
    elif temp_f >= 75: return +0.05
    elif temp_f >= 60: return  0.00
    elif temp_f >= 50: return -0.05
    else:              return -0.10


def wind_adjustment(wind_mph, direction):
    """
    Returns run adjustment based on wind.
    direction: 'out' (blowing toward OF), 'in' (toward home), 'cross' or 'calm'
    """
    if direction == "out":
        if wind_mph >= 10: return +0.15
        elif wind_mph >= 5: return +0.08
        else: return 0.00
    elif direction == "in":
        if wind_mph >= 10: return -0.15
        elif wind_mph >= 5: return -0.08
        else: return 0.00
    else:
        return 0.00  # crosswind or calm


def weather_factor(home_team, temp_f=72, wind_mph=0, wind_dir="calm", roof_closed=False):
    """
    Combined weather multiplier.
    Roofed parks with roof closed always return 1.00.
    """
    if home_team in ROOFED_PARKS or roof_closed:
        return 1.00
    temp_adj = temperature_adjustment(temp_f)
    wind_adj = wind_adjustment(wind_mph, wind_dir)
    return 1.00 + temp_adj + wind_adj


# ─────────────────────────────────────────────
# EARLY SEASON CONFIDENCE DISCOUNT
# ─────────────────────────────────────────────

def confidence_discount(game_number):
    """
    Reduces projected total during early season when
    team wRC+ samples are too small to be reliable.
    game_number = games played so far in the season.
    """
    if game_number <= 15:  return 0.90
    elif game_number <= 40: return 0.95
    else:                   return 1.00


# ─────────────────────────────────────────────
# CORE CALCULATIONS
# ─────────────────────────────────────────────

def blended_estimator(xfip, siera):
    """Blend xFIP and SIERA. SIERA weighted higher (more predictive)."""
    return (xfip * XFIP_WEIGHT) + (siera * SIERA_WEIGHT)


def pitcher_suppression(xfip, siera):
    """How much does this pitcher suppress vs league average?"""
    blended = blended_estimator(xfip, siera)
    return BASELINE_ERA / blended


def expected_runs(wrc_plus, opp_xfip, opp_siera, park_factor, w_factor):
    """Expected runs scored by a team in a game."""
    offense  = wrc_plus / 100
    pitching = pitcher_suppression(opp_xfip, opp_siera)
    return LEAGUE_AVG_RUNS * offense * pitching * park_factor * w_factor


# ─────────────────────────────────────────────
# DECISION ENGINE
# ─────────────────────────────────────────────

def ou_decision(projected, vegas_line):
    """Returns betting recommendation based on gap vs Vegas line."""
    gap = projected - vegas_line
    if gap < -1.5:
        return "⬇⬇ STRONG UNDER"
    elif gap < -0.5:
        return "⬇  UNDER"
    elif gap <= 0.5:
        return "—  NO BET (too close)"
    elif gap <= 1.5:
        return "⬆  OVER"
    else:
        return "⬆⬆ STRONG OVER"


# ─────────────────────────────────────────────
# MAIN GAME FUNCTION
# ─────────────────────────────────────────────

def project_game(
    # Teams
    home_team, away_team,
    # Offense
    home_wrc, away_wrc,
    # Starting pitchers (opponent's pitcher)
    home_sp_xfip, home_sp_siera,   # pitcher facing away batters (home SP)
    away_sp_xfip, away_sp_siera,   # pitcher facing home batters (away SP)
    # Vegas
    vegas_ou,
    # Weather (optional)
    temp_f=72, wind_mph=0, wind_dir="calm", roof_closed=False,
    # Season context
    games_played=5
):
    park  = PARK_FACTORS.get(home_team, 1.00)
    wfact = weather_factor(home_team, temp_f, wind_mph, wind_dir, roof_closed)
    disc  = confidence_discount(games_played)

    away_runs = expected_runs(away_wrc, home_sp_xfip, home_sp_siera, park, wfact)
    home_runs = expected_runs(home_wrc, away_sp_xfip, away_sp_siera, park, wfact)

    raw_total  = away_runs + home_runs
    adj_total  = raw_total * disc
    decision   = ou_decision(adj_total, vegas_ou)

    blended_home_sp = blended_estimator(home_sp_xfip, home_sp_siera)
    blended_away_sp = blended_estimator(away_sp_xfip, away_sp_siera)

    print(f"\n{'='*60}")
    print(f"  {away_team} @ {home_team}")
    print(f"{'='*60}")
    print(f"  Pitchers  :  {away_team} SP blended {blended_away_sp:.2f}  |  "
          f"{home_team} SP blended {blended_home_sp:.2f}")
    print(f"  Offense   :  {away_team} wRC+ {away_wrc}  |  {home_team} wRC+ {home_wrc}")
    print(f"  Park      :  {home_team} factor {park:.2f}")
    print(f"  Weather   :  {temp_f}°F, wind {wind_mph}mph {wind_dir} → factor {wfact:.2f}")
    print(f"  Season    :  Game ~{games_played} → confidence {disc:.0%}")
    print(f"  ─────────────────────────────────────────────────────")
    print(f"  {away_team} proj runs  :  {away_runs:.2f}")
    print(f"  {home_team} proj runs  :  {home_runs:.2f}")
    print(f"  Raw total         :  {raw_total:.2f}")
    print(f"  Adjusted total    :  {adj_total:.2f}")
    print(f"  Vegas O/U         :  {vegas_ou}")
    print(f"  Gap               :  {adj_total - vegas_ou:+.2f}")
    print(f"  Decision          :  {decision}")
    print(f"{'='*60}")
    return adj_total


# ─────────────────────────────────────────────
# TODAY'S GAMES — March 27, 2026
# ─────────────────────────────────────────────

if __name__ == "__main__":

    print("\n" + "★"*60)
    print("  MLB O/U MODEL — March 27, 2026")
    print("  Formula: mlb_ou_formula.md")
    print("★"*60)

    # Format: project_game(
    #   home, away,
    #   home_wrc, away_wrc,
    #   home_sp_xfip, home_sp_siera,  ← pitcher FACING away team
    #   away_sp_xfip, away_sp_siera,  ← pitcher FACING home team
    #   vegas_ou,
    #   temp_f, wind_mph, wind_dir, roof_closed,
    #   games_played
    # )

    # ── FINAL GAMES ──────────────────────────
    project_game(
        "SFG", "NYY", 85, 102,
        4.29, 4.17,   # Ray facing NYY
        3.77, 3.84,   # Schlittler facing SFG
        7.5,
        temp_f=62, wind_mph=5, wind_dir="calm", roof_closed=False,
        games_played=2
    )

    project_game(
        "MIA", "COL", 100, 100,
        4.80, 4.60,   # Alcantara facing COL
        3.20, 3.10,   # Freeland facing MIA
        7.0,
        temp_f=77, wind_mph=10, wind_dir="cross", roof_closed=True,
        games_played=2
    )

    project_game(
        "ATL", "KCR", 130, 100,
        2.50, 2.60,   # Ragans facing ATL
        2.98, 2.88,   # Sale facing KC
        7.5,
        temp_f=75, wind_mph=12, wind_dir="cross", roof_closed=False,
        games_played=2
    )

    project_game(
        "TOR", "ATH", 173, 100,
        4.63, 4.61,   # Severino facing TOR
        3.60, 3.70,   # Gausman facing ATH
        8.5,
        temp_f=29, wind_mph=10, wind_dir="calm", roof_closed=True,
        games_played=2
    )

    # ── LIVE GAMES ───────────────────────────
    project_game(
        "HOU", "LAA", 20, 133,
        4.28, 4.34,   # Kikuchi facing HOU
        4.50, 4.50,   # Burrows facing LAA (est)
        9.0,
        roof_closed=True,
        games_played=2
    )

    project_game(
        "SDP", "DET", 35, 133,
        3.34, 3.66,   # Framber facing SD
        3.50, 3.60,   # M. King facing DET (est)
        7.5,
        temp_f=67, wind_mph=5, wind_dir="calm", roof_closed=False,
        games_played=2
    )

    project_game(
        "SEA", "CLE", 136, 170,
        4.08, 4.35,   # G. Williams facing SEA
        3.30, 3.40,   # G. Kirby facing CLE (est)
        7.0,
        roof_closed=True,
        games_played=2
    )

    project_game(
        "LAD", "ARI", 147, 30,
        4.40, 4.50,   # R. Nelson facing LAD (est)
        3.37, 3.20,   # E. Sheehan facing ARI
        7.5,
        temp_f=75, wind_mph=8, wind_dir="out", roof_closed=False,
        games_played=2
    )