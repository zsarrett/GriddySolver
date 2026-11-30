# Renders the solved lineup as a matplotlib figure of the board: 9 nodes
# connected by the same edges defined in solver.py, colored by chemistry.
# main.py calls draw_board() (pops a window via plt.show()); app.py calls
# build_board_figure() directly and hands the figure to st.pyplot() instead.

import matplotlib.pyplot as plt

from solver import EDGES, chemistry

# Pure matplotlib 'yellow' (#FFFF00) has almost no contrast against a white
# background once it's a thin anti-aliased line rather than a large outlined
# marker — it visually disappears, especially once the figure gets scaled
# down (e.g. rendered at half-width in app.py's two-column layout). This
# amber shade keeps the same "partial chemistry" meaning but stays visible.
CHEM_1_COLOR = '#E6B800'

# Hand-placed (x, y) position for each slot, laid out to roughly match the
# real game's board shape: RB1/WR1 up top, the QB/FLEX row in the middle,
# WR2/TE/RB2 along the bottom.
COORDS = {
    "RB1": (2, 4),
    "WR1": (6, 4),
    "FLEX1": (0, 2),
    "QB1": (3, 2),
    "QB2": (5, 2),
    "FLEX2": (8, 2),
    "WR2": (2, 0),
    "TE": (4, -1),
    "RB2": (6, 0)
}


def build_board_figure(assignment, chem_map):
    # assignment: slot -> Player (the solved lineup). chem_map: slot -> total
    # chemistry points at that slot (both come from solver.solve()).
    fig, ax = plt.subplots(figsize=(8, 6))

    # Edges: color reflects the chemistry score of that specific pair.
    for a, b in EDGES:
        p1, p2 = assignment[a], assignment[b]
        c = chemistry(p1, p2)
        if c == 2: color = 'green'
        elif c == 1: color = CHEM_1_COLOR
        else: color = 'red'

        x1, y1 = COORDS[a]
        x2, y2 = COORDS[b]
        ax.plot([x1, x2], [y1, y2], color=color, linewidth=2.5, zorder=0)

    # Nodes: color reflects each slot's *total* chemistry across all its edges,
    # matching the +11/+6 bonus thresholds from score_lineup().
    for pos, (x, y) in COORDS.items():
        player = assignment[pos]
        c = chem_map[pos]

        if c >= 4: color = 'green'
        elif c >= 2: color = CHEM_1_COLOR
        else: color = 'red'

        ax.scatter(x, y, s=300, color=color, edgecolors='black')
        ax.text(x, y + 0.2, f"{pos}\n{player.name}", ha='center')
        ax.text(x, y - 0.2, f"Chem: {c}", ha='center', fontsize=8)

    ax.axis('off')
    return fig


def draw_board(assignment, chem_map):
    # CLI-only convenience: build the figure and pop it in a window.
    build_board_figure(assignment, chem_map)
    plt.show()
