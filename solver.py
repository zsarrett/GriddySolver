# Core game logic: the board layout, chemistry rules, scoring, and the
# brute-force solver that finds the best of all possible arrangements for
# a given 9-player roster. Both main.py (CLI) and app.py (web) call solve()
# from here, neither reimplements this logic itself.

from itertools import permutations, combinations

# --- Board slots ---
# The 9 positions on the board. Order here doesn't matter functionally, it's
# just the fixed set of keys used throughout (assignment dicts, chem_map, etc).
SLOTS = ["RB1","WR1","FLEX1","QB1","QB2","FLEX2","WR2","TE","RB2"]

# --- Connections ---
# Which slot pairs are "linked" on the board. Chemistry is only scored
# between players occupying two ends of one of these edges, matching the
# actual connection lines drawn in the game.
EDGES = [
    ("RB1","WR1"), ("RB1","FLEX1"), ("RB1","QB1"),
    ("WR1","QB2"), ("WR1","FLEX2"), ("FLEX1","QB1"),
    ("QB2","FLEX2"), ("WR2","TE"), ("TE","RB2"),
    ("FLEX1","WR2"), ("QB1","WR2"), ("QB2","RB2"), ("FLEX2","RB2"),
    ("QB1","TE"), ("QB2","TE")
]

# --- Chemistry Rules ---
def chemistry(p1,p2):
    # Same real team beats everything else (2 pts). Otherwise, same draft
    # class AND same division is also worth the full 2 pts; matching just
    # one of those two is a partial 1 pt. No overlap at all scores 0.
    if p1.team==p2.team: return 2
    if p1.draft==p2.draft and p1.division==p2.division: return 2
    if p1.draft==p2.draft or p1.division==p2.division: return 1
    return 0

# --- Scoring ---
def score_lineup(assignment):
    # assignment: dict of slot -> Player, e.g. {"QB1": <Player>, ...}
    # Total score = sum of each player's raw talent value, plus points for
    # every chemistry-linked edge, plus a flat bonus per slot whose combined
    # edge chemistry crosses a threshold (this rewards players sitting at
    # well-connected hub slots like QB1/QB2, which touch more edges).
    total = sum(p.talent for p in assignment.values())

    chem_points = 0
    chem_map = {pos:0 for pos in assignment}  # per-slot chemistry total, for the board coloring too

    for a, b in EDGES:
        c = chemistry(assignment[a], assignment[b])
        chem_points += c
        chem_map[a] += c
        chem_map[b] += c

    total += chem_points

    for pos, c in chem_map.items():
        if c >= 4:
            total += 11
        elif c >= 2:
            total += 6

    return total, chem_map

# --- Solver ---
def solve(players):
    # Brute-forces every legal way to place `players` (an unordered pool of
    # exactly 9) onto the 9 slots, and returns whichever arrangement scores
    # highest. Requires exactly 2 QBs, >=2 RBs, >=2 WRs, >=1 TE (the two
    # FLEX slots soak up whatever RB/WR/TE players are left over)
    qbs=[p for p in players if p.position=="QB"]
    rbs=[p for p in players if p.position=="RB"]
    wrs=[p for p in players if p.position=="WR"]
    tes=[p for p in players if p.position=="TE"]

    if len(qbs)!=2 or len(tes)<1 or len(rbs)<2 or len(wrs)<2:
        raise ValueError("Invalid player set")

    best_score=-1
    best_assignment=None
    best_chem_map=None

    # QB order matters (QB1 vs QB2 touch different edges)
    # which 2 RBs/WRs/1 TE form the "core" doesn't care about order yet
    for qb_perm in permutations(qbs,2):
        for rb_core in combinations(rbs,2):
            rem_rbs=[p for p in rbs if p not in rb_core]
            for wr_core in combinations(wrs,2):
                rem_wrs=[p for p in wrs if p not in wr_core]
                for te_core in combinations(tes,1):
                    rem_tes=[p for p in tes if p not in te_core]
                    # Whatever RB/WR/TE didn't make the core must be exactly
                    # the 2 FLEX players. Otherwise, this combination is invalid.
                    flex_pool=rem_rbs+rem_wrs+rem_tes
                    if len(flex_pool)!=2: continue

                    for rb_order in permutations(rb_core):
                        for wr_order in permutations(wr_core):
                            for flex_order in permutations(flex_pool):
                                assignment={
                                    "QB1":qb_perm[0],"QB2":qb_perm[1],
                                    "RB1":rb_order[0],"RB2":rb_order[1],
                                    "WR1":wr_order[0],"WR2":wr_order[1],
                                    "TE":te_core[0],
                                    "FLEX1":flex_order[0],"FLEX2":flex_order[1]
                                }

                                score, chem_map = score_lineup(assignment)

                                if score>best_score:
                                    best_score=score
                                    best_assignment=assignment
                                    best_chem_map=chem_map

    return best_score,best_assignment,best_chem_map
