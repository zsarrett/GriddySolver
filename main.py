# Terminal version of the lineup solver. This is the original interface;
# app.py (Streamlit) is the newer web version of the same underlying logic
# (player_input's database helpers, solver.solve, board.draw_board).
# Run with: python main.py

from player_input import build_roster
from solver import solve
from board import draw_board

if __name__=="__main__":
    # Prompts for 9 players one at a time (search-by-name, with manual
    # entry as a fallback), then finds and displays the best arrangement.
    players=build_roster()

    score,lineup,chem_map=solve(players)

    print(f"\nOptimal Score: {score}\n")
    for pos,p in lineup.items():
        print(f"{pos}: {p.name} ({p.team})")

    draw_board(lineup, chem_map)
