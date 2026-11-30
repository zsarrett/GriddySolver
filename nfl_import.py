# Pulls real, current NFL roster data from Sleeper's free public API
# (no key/signup required) so the player database doesn't have to be
# hand-maintained. Used by app.py's "Update from NFL rosters" sidebar button.

import requests

from models import TEAM_TO_DIVISION, POSITIONS

SLEEPER_PLAYERS_URL = "https://api.sleeper.app/v1/players/nfl"


def fetch_active_players():
    # Sleeper returns one giant JSON object keyed by player_id, covering every
    # player it has ever tracked (active, retired, practice squad, etc.) across
    # every position (including non-fantasy ones like OL/DL/LB). We only want
    # players who are currently active and play a position our board uses.
    resp = requests.get(SLEEPER_PLAYERS_URL, timeout=30)
    resp.raise_for_status()
    data = resp.json()

    entries = []
    for p in data.values():
        if not p.get("active"):
            continue
        position = p.get("position")
        if position not in POSITIONS:
            continue
        team = p.get("team")
        if team not in TEAM_TO_DIVISION:
            # Free agents (team is null) and any team code we don't recognize
            # get skipped rather than crashing Player() later on a bad lookup.
            continue
        name = p.get("full_name")
        # Real NFL draft year lives in metadata.rookie_year, not a top-level
        # field. A handful of players (mostly UDFAs) don't have it. Skip them
        # rather than guess, since chemistry scoring depends on this being right.
        rookie_year = (p.get("metadata") or {}).get("rookie_year")
        if not name or not rookie_year:
            continue
        entries.append({
            "name": name,
            "team": team,
            "draft": int(rookie_year),
            "position": position,
            "source": "sleeper",
        })

    return entries


def merge_into_db(db, new_entries):
    # Additive merge: only appends players not already present (by name/team/
    # position). Doesn't update existing rows, so a trade won't overwrite a
    # player's old team here. Re-running this after a trade adds a second
    # row for the new team rather than fixing the old one.
    existing = {(e["name"], e["team"], e["position"]) for e in db}
    added = 0
    for e in new_entries:
        key = (e["name"], e["team"], e["position"])
        if key in existing:
            continue
        db.append(e)
        existing.add(key)
        added += 1
    return added
