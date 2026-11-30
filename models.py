# Shared data model used by every other file in this project: the CLI
# (main.py + player_input.py), the web app (app.py), the solver (solver.py),
# the board renderer (board.py), and the NFL data importer (nfl_import.py)
# all import Player/TALENT_MAP/TEAM_TO_DIVISION/POSITIONS from here so
# there's exactly one definition of what a "player" is.

# Talent tier -> raw point value. Higher rarity cards score more base points
# before any chemistry bonus is added.
TALENT_MAP = {"Bronze": 3, "Silver": 5, "Gold": 8, "Platinum": 11, "Hero": 15}

# Real NFL team -> division, used by chemistry() in solver.py: two players
# from the same division get a partial chemistry bonus.
TEAM_TO_DIVISION = {
    "BUF": "AFC East", "MIA": "AFC East", "NE": "AFC East", "NYJ": "AFC East",
    "BAL": "AFC North", "CIN": "AFC North", "CLE": "AFC North", "PIT": "AFC North",
    "HOU": "AFC South", "IND": "AFC South", "JAX": "AFC South", "TEN": "AFC South",
    "DEN": "AFC West", "KC": "AFC West", "LV": "AFC West", "LAC": "AFC West",
    "DAL": "NFC East", "NYG": "NFC East", "PHI": "NFC East", "WAS": "NFC East",
    "CHI": "NFC North", "DET": "NFC North", "GB": "NFC North", "MIN": "NFC North",
    "ATL": "NFC South", "CAR": "NFC South", "NO": "NFC South", "TB": "NFC South",
    "ARI": "NFC West", "LAR": "NFC West", "SF": "NFC West", "SEA": "NFC West",
}

# The only positions the board's 9 slots ever need: RB1/RB2, WR1/WR2, QB1/QB2,
# TE, and the two FLEX slots (which accept RB, WR, or TE).
POSITIONS = ["QB", "RB", "WR", "TE"]


class Player:
    # A single roster card. division and talent are derived at construction
    # time from team/talent-tier so the rest of the code never has to look
    # those mappings up again.
    def __init__(self, name, team, draft, position, talent):
        self.name = name
        self.team = team
        self.draft = draft
        self.position = position
        self.division = TEAM_TO_DIVISION[team]
        self.talent = TALENT_MAP[talent]
