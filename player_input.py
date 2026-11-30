# Player search/lookup database (players_db.json) plus the terminal-based
# roster-building flow used by main.py. app.py (the Streamlit UI) reuses
# load_database/save_database/search_players from here too, so this module
# is the single source for reading/writing the JSON player database.

import json
from pathlib import Path

from models import Player, TEAM_TO_DIVISION, TALENT_MAP, POSITIONS

DB_PATH = Path(__file__).parent / "players_db.json"
TALENT_CHOICES = list(TALENT_MAP.keys())


def load_database():
    # players_db.json is a flat list of dicts: {name, team, draft, position, source}.
    # "source" is "sleeper" (imported from the NFL API, see nfl_import.py) or
    # "manual" is typed in by hand (used to tell the two apart if we ever want
    # to purge one group without re-fetching from the API to figure out which is which)
    with open(DB_PATH) as f:
        return json.load(f)


def save_database(db):
    with open(DB_PATH, "w") as f:
        json.dump(db, f, indent=2)


def entry_exists(db, name, team, position):
    # Dedup key intentionally ignores "source" and "draft". The same real
    # person shouldn't get a second row just because one copy came from the
    # API and another was typed in by hand before that import ran.
    return any(e["name"] == name and e["team"] == team and e["position"] == position for e in db)


def search_players(db, query):
    # Simple case-insensitive substring match on name.
    q = query.strip().lower()
    return [p for p in db if q in p["name"].lower()]


def prompt_talent():
    # Accepts either the full tier name or just its first letter (e.g. "p" -> Platinum).
    while True:
        raw = input(f"  Talent ({'/'.join(TALENT_CHOICES)}): ").strip().lower()
        for choice in TALENT_CHOICES:
            if raw == choice.lower() or raw == choice[0].lower():
                return choice
        print("  Not a valid talent tier, try again.")


def manual_entry(db, name=None):
    # Fallback path when a typed name isn't found in the database (or the
    # user explicitly wants to add a new one). Collects the rest of the
    # player's info by hand and optionally saves it for future searches.
    if name is None:
        name = input("  Name: ").strip()
    while True:
        team = input("  Team abbreviation (e.g. KC): ").strip().upper()
        if team in TEAM_TO_DIVISION:
            break
        print("  Unknown team abbreviation, try again.")
    while True:
        position = input(f"  Position ({'/'.join(POSITIONS)}): ").strip().upper()
        if position in POSITIONS:
            break
        print("  Not a valid position, try again.")
    while True:
        draft_raw = input("  Draft year: ").strip()
        if draft_raw.isdigit():
            draft = int(draft_raw)
            break
        print("  Enter a 4-digit year.")

    entry = {"name": name, "team": team, "draft": draft, "position": position, "source": "manual"}
    if input("  Save this player for future searches? (y/n): ").strip().lower() == "y":
        if not entry_exists(db, name, team, position):
            db.append(entry)
            save_database(db)

    return entry


def choose_from_matches(matches):
    # Numbered picker used when a search returns more than one player
    # (e.g. two players named "Johnson" at different teams/positions).
    for i, m in enumerate(matches, 1):
        print(f"  {i}. {m['name']} - {m['team']} {m['position']} ({m['draft']})")
    print(f"  {len(matches) + 1}. None of these / manual entry")
    while True:
        raw = input("  Select: ").strip()
        if raw.isdigit() and 1 <= int(raw) <= len(matches) + 1:
            idx = int(raw)
            return matches[idx - 1] if idx <= len(matches) else None
        print("  Invalid selection.")


def prompt_for_player(db, slot_label):
    # Full flow for one roster slot: search by name, disambiguate if needed,
    # fall back to manual entry if nothing matches, then ask for talent tier.
    print(f"\n--- {slot_label} ---")
    query = input("  Player name: ").strip()
    matches = search_players(db, query)

    if matches:
        entry = choose_from_matches(matches)
        if entry is None:
            entry = manual_entry(db, name=query)
    else:
        print("  No matches found.")
        entry = manual_entry(db, name=query)

    talent = prompt_talent()
    return Player(entry["name"], entry["team"], entry["draft"], entry["position"], talent)


def build_roster(n=9):
    # Entry point used by main.py's CLI flow. Repeats prompt_for_player
    # until all 9 roster slots are filled.
    db = load_database()
    return [prompt_for_player(db, f"Player {i}/{n}") for i in range(1, n + 1)]
