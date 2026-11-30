# Web UI for the lineup solver (Streamlit). Run with: python -m streamlit run app.py
#
# Layout: a sidebar for managing the player database (pull real rosters from
# the NFL API, or add a player by hand), and a main board-shaped grid of 9
# search boxes (one per slot) each locked to the position(s) legal for
# that slot. Filling all 9 and clicking "Solve Lineup" hands the picks to
# solver.solve() and renders the result with board.build_board_figure().
#
# Note: the slot labels here (RB1, QB1, etc.) are just how the picker boxes
# are arranged on screen. solve() still searches every possible arrangement
# of the 9 players you pick, so the optimized lineup may place a player in a
# different slot than the one you typed their name into.

import requests
import streamlit as st

from models import Player, TEAM_TO_DIVISION, TALENT_MAP, POSITIONS
from player_input import load_database, save_database, search_players, entry_exists
from solver import solve
from board import build_board_figure
import nfl_import

st.set_page_config(page_title="Griddy Lineup Solver", layout="wide")

TALENT_CHOICES = list(TALENT_MAP.keys())
TEAM_CHOICES = sorted(TEAM_TO_DIVISION.keys())

# Which real positions are legal in each board slot. RB/WR/QB slots are
# locked to one position; FLEX slots accept any skill-position player.
SLOT_POSITIONS = {
    "RB1": ["RB"], "RB2": ["RB"],
    "WR1": ["WR"], "WR2": ["WR"],
    "QB1": ["QB"], "QB2": ["QB"],
    "TE": ["TE"],
    "FLEX1": ["RB", "WR", "TE"], "FLEX2": ["RB", "WR", "TE"],
}

# The player database is loaded once per browser session and kept in
# session_state so edits (manual adds, NFL roster imports) persist across
# Streamlit's reruns without re-reading the file on every keystroke.
if "db" not in st.session_state:
    st.session_state.db = load_database()

with st.sidebar:
    st.header("Player Database")
    st.caption(f"{len(st.session_state.db)} players saved")

    # Re-fetches the current NFL active roster and appends anyone not
    # already present (see nfl_import.merge_into_db for the dedup rule).
    if st.button("Update from NFL rosters"):
        with st.spinner("Fetching current NFL rosters..."):
            try:
                fetched = nfl_import.fetch_active_players()
            except requests.RequestException as e:
                st.error(f"Couldn't reach the NFL roster source: {e}")
            else:
                added = nfl_import.merge_into_db(st.session_state.db, fetched)
                save_database(st.session_state.db)
                st.success(f"Added {added} new player(s) — {len(fetched) - added} were already up to date.")

    # Standalone way to add a player (e.g. one of the game's made-up
    # characters that will never show up in a real NFL data source) without
    # needing to be in the middle of filling out a board slot.
    with st.expander("Add a player manually"):
        m_name = st.text_input("Name", key="sidebar_name")
        m_team = st.selectbox("Team", TEAM_CHOICES, index=None, placeholder="Team", key="sidebar_team")
        m_position = st.selectbox("Position", POSITIONS, index=None, placeholder="Position", key="sidebar_pos")
        m_draft = st.number_input("Draft year", min_value=1990, max_value=2030, step=1, value=None, key="sidebar_draft")
        if st.button("Add player"):
            if m_name and m_team and m_position and m_draft:
                if entry_exists(st.session_state.db, m_name.strip(), m_team, m_position):
                    st.warning("That player is already in the database.")
                else:
                    entry = {"name": m_name.strip(), "team": m_team, "draft": int(m_draft), "position": m_position, "source": "manual"}
                    st.session_state.db.append(entry)
                    save_database(st.session_state.db)
                    st.success(f"Added {m_name} ({m_team} {m_position}, {m_draft}).")
            else:
                st.warning("Fill in all fields first.")


def option_label(entry):
    # How a database entry is displayed in dropdowns/captions, e.g.
    # "Patrick Mahomes: KC QB (2017)".
    return f"{entry['name']}: {entry['team']} {entry['position']} ({entry['draft']})"


def player_slot(key):
    # Renders one slot's picker (used inside a slot_box container) and
    # returns a Player once a database match (or manual entry) and a talent
    # tier have both been chosen, or None if the slot isn't complete yet.
    db = st.session_state.db
    allowed_positions = SLOT_POSITIONS[key]
    name = st.text_input(
        "Name", key=f"name_{key}", placeholder="Player name...", label_visibility="collapsed"
    )

    entry = None
    if name.strip():
        all_matches = search_players(db, name)
        # Position-lock: only matches that are legal for this slot count.
        matches = [m for m in all_matches if m["position"] in allowed_positions]
        if len(matches) == 1:
            entry = matches[0]
            st.caption(f"Matched: {option_label(entry)}")
        elif len(matches) > 1:
            # Disambiguate same-name players (e.g. two "Johnson"s) by team/position/year.
            entry = st.selectbox(
                "Which one?",
                matches,
                index=None,
                placeholder="Multiple matches, pick one...",
                format_func=option_label,
                key=f"match_{key}",
                label_visibility="collapsed",
            )
        else:
            # No match at this slot's position. If the name exists under a
            # *different* position, say so. Probably a wrong-slot mistake
            # rather than a new player.
            other_position_matches = [m for m in all_matches if m not in matches]
            if other_position_matches:
                found_as = "/".join(sorted({m["position"] for m in other_position_matches}))
                st.caption(f"No {'/'.join(allowed_positions)} named '{name}' — found as {found_as} instead. Add below if this is a different player:")
            else:
                st.caption("Not in database — fill in details to add them:")
            # Inline manual-entry fields appear automatically, no separate
            # "add manually" menu item needed.
            team = st.selectbox("Team", TEAM_CHOICES, index=None, placeholder="Team", key=f"team_{key}")
            if len(allowed_positions) == 1:
                # Slot only allows one position, so just use it, no need to ask.
                position = allowed_positions[0]
                st.caption(f"Position: {position}")
            else:
                position = st.selectbox("Position", allowed_positions, index=None, placeholder="Position", key=f"pos_{key}")
            draft = st.number_input(
                "Draft year", min_value=1990, max_value=2030, step=1, value=None, key=f"draft_{key}"
            )
            save = st.checkbox("Save for next time", value=True, key=f"save_{key}")
            if team and position and draft:
                entry = {"name": name.strip(), "team": team, "draft": int(draft), "position": position, "source": "manual"}
                if save and not entry_exists(db, entry["name"], team, position):
                    db.append(entry)
                    save_database(db)

    talent = st.selectbox(
        "Talent",
        TALENT_CHOICES,
        index=None,
        placeholder="Talent tier...",
        key=f"talent_{key}",
        label_visibility="collapsed",
    )

    if entry and talent:
        return Player(entry["name"], entry["team"], entry["draft"], entry["position"], talent)
    return None


# Filled in by slot_box() as each of the 9 boxes renders; read back after
# the grid to check completeness and build the roster passed to solve().
players = {}


def slot_box(label):
    with st.container(border=True):
        st.markdown(f"**{label}**")
        players[label] = player_slot(label)


st.title("Griddy Lineup Solver")
st.caption(
    "Type a name in each slot. Matches autofill, unknown names let you add them on the spot. "
    "The layout below just mirrors the board's shape for picking your 9 players; "
    "Solve still searches every arrangement and may place them in different slots than shown here."
)

# Three rows approximating the real board's shape (see board.py's COORDS):
# RB1/WR1 wide up top, the four QB/FLEX slots across the middle,
# WR2/TE/RB2 along the bottom.
row1 = st.columns(2)
with row1[0]: slot_box("RB1")
with row1[1]: slot_box("WR1")

row2 = st.columns(4)
with row2[0]: slot_box("FLEX1")
with row2[1]: slot_box("QB1")
with row2[2]: slot_box("QB2")
with row2[3]: slot_box("FLEX2")

row3 = st.columns(3)
with row3[0]: slot_box("WR2")
with row3[1]: slot_box("TE")
with row3[2]: slot_box("RB2")

st.divider()

if st.button("Solve Lineup", type="primary"):
    missing = [label for label, p in players.items() if p is None]
    if missing:
        st.error(f"Finish filling in: {', '.join(missing)}")
    else:
        try:
            score, lineup, chem_map = solve(list(players.values()))
        except ValueError as e:
            st.error(f"{e}. You need exactly 2 QBs, at least 2 RBs, at least 2 WRs, and at least 1 TE.")
        else:
            st.success(f"Optimal Score: {score}")
            left, right = st.columns([1, 1])
            with left:
                st.pyplot(build_board_figure(lineup, chem_map))
            with right:
                for pos, p in lineup.items():
                    st.write(f"**{pos}**: {p.name} ({p.team})")
