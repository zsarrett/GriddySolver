import matplotlib.pyplot as plt
from itertools import permutations, combinations

# --- Talent mapping ---
TALENT_MAP = {"Bronze":3,"Silver":5,"Gold":8,"Platinum":11,"Hero":15}

# --- Positions ---
POSITIONS = ["RB1","WR1","FLEX1","QB1","QB2","FLEX2","WR2","TE","RB2"]

EDGES = [
    ("RB1","WR1"), ("RB1","FLEX1"), ("RB1","QB1"),
    ("WR1","QB2"), ("WR1","FLEX2"), ("FLEX1","QB1"),
    ("QB2","FLEX2"), ("WR2","TE"), ("TE","RB2"),
    ("FLEX1","WR2"), ("QB1","WR2"), ("QB2","RB2"), ("FLEX2","RB2"),
    ("QB1", "TE"), ("QB2", "TE")
]

TEAM_TO_DIVISION = {
    "BUF":"AFC East","MIA":"AFC East","NE":"AFC East","NYJ":"AFC East",
    "BAL":"AFC North","CIN":"AFC North","CLE":"AFC North","PIT":"AFC North",
    "HOU":"AFC South","IND":"AFC South","JAX":"AFC South","TEN":"AFC South",
    "DEN":"AFC West","KC":"AFC West","LV":"AFC West","LAC":"AFC West",
    "DAL":"NFC East","NYG":"NFC East","PHI":"NFC East","WAS":"NFC East",
    "CHI":"NFC North","DET":"NFC North","GB":"NFC North","MIN":"NFC North",
    "ATL":"NFC South","CAR":"NFC South","NO":"NFC South","TB":"NFC South",
    "ARI":"NFC West","LAR":"NFC West","SF":"NFC West","SEA":"NFC West",
}

class Player:
    def __init__(self,name,team,draft,position,talent):
        self.name=name
        self.team=team
        self.draft=draft
        self.position=position
        self.division=self.get_division(team)
        self.talent=TALENT_MAP[talent]
    def get_division(self,team):
        if team not in TEAM_TO_DIVISION:
            raise ValueError(f"Unknown team: {team}")
        return TEAM_TO_DIVISION[team]

def chemistry(p1,p2):
    if p1.team==p2.team: return 2
    if p1.draft==p2.draft and p1.division==p2.division: return 2
    if p1.draft==p2.draft or p1.division==p2.division: return 1
    return 0

# def score_lineup(assignment):
#     total=sum(p.talent for p in assignment.values())
#     chem_map={pos:0 for pos in assignment}
#     for a,b in EDGES:
#         c=chemistry(assignment[a],assignment[b])
#         chem_map[a]+=c
#         chem_map[b]+=c
#     for pos in chem_map:
#         c=chem_map[pos]
#         if c>=4: total+=11
#         elif c>=2: total+=6
#     print (chem_map)
#     return total

def score_lineup(assignment):
    total = sum(p.talent for p in assignment.values())  # base talent points
    
    chem_points = 0  # points from chemistry lines themselves
    chem_map = {pos:0 for pos in assignment}  # chemistry per player
    
    # Calculate chemistry for each edge (count each edge only once)
    for a, b in EDGES:
        c = chemistry(assignment[a], assignment[b])
        chem_points += c  # add chemistry points to total
        chem_map[a] += c
        chem_map[b] += c

    total += chem_points  # add chemistry points from lines

    # Add chemistry bonuses per player
    for pos, c in chem_map.items():
        if c >= 4:
            total += 11
        elif c >= 2:
            total += 6

    return total

def solve(players):
    qbs=[p for p in players if p.position=="QB"]
    rbs=[p for p in players if p.position=="RB"]
    wrs=[p for p in players if p.position=="WR"]
    tes=[p for p in players if p.position=="TE"]

    if len(qbs)!=2 or len(tes)<1 or len(rbs)<2 or len(wrs)<2:
        raise ValueError("Invalid player set")

    best_score=-1
    best_assignment=None
    for qb_perm in permutations(qbs,2):
        for rb_core in combinations(rbs,2):
            rem_rbs=[p for p in rbs if p not in rb_core]
            for wr_core in combinations(wrs,2):
                rem_wrs=[p for p in wrs if p not in wr_core]
                for te_core in combinations(tes,1):
                    rem_tes=[p for p in tes if p not in te_core]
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
                                score=score_lineup(assignment)
                                if score>best_score:
                                    best_score=score
                                    best_assignment=assignment
    return best_score,best_assignment

# --- Visualization ---
def draw_board(assignment):
    # Positions in 2D coordinates
   # New coordinates for proper formation
    coords = {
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

    plt.figure(figsize=(8,6))
    ax=plt.gca()

    # Draw edges with chemistry color
    for a,b in EDGES:
        p1,p2=assignment[a],assignment[b]
        c=chemistry(p1,p2)
        if c==2: color='green'
        elif c==1: color='yellow'
        else: color='red'
        x1,y1=coords[a]
        x2,y2=coords[b]
        ax.plot([x1,x2],[y1,y2],color=color,linewidth=2,zorder=0)

    # Draw nodes
    for pos,(x,y) in coords.items():
        player=assignment[pos]
        ax.scatter(x,y,s=100,color='skyblue')
        ax.text(x,y+0.1,f"{pos}\n{player.name}",ha='center',va='bottom')

    ax.axis('off')
    plt.show()

# --- Example usage ---
if __name__=="__main__":
    players=[
    #AFC East

        # Player("Maye","NE",2024,"QB","Platinum"),
        # Player("Henry","NE",2016,"TE","Silver"), 
        Player("Diggs","NE",2015,"WR","Gold"), 


        #Player("Wilson","NYJ",2022,"WR","Hero"), 
        Player("Wilson","NYJ",2022,"WR","Platinum"), 

        # Player("Davis","BUF",2024,"RB","Bronze"), 
        # Player("Cook","BUF",2022,"RB","Platinum"),
        # Player("Allen", "BUF", 2018, "QB", "Platinum"),
        # Player("Shakir", "BUF", 2022, "WR", "Silver"),
        Player("Coleman", "BUF", 2024, "WR", "Bronze"),


        # Player("Willis", "MIA", 2022, "QB", "Bronze"),

    #AFC North
        # Player("Rodgers","PIT",2005,"QB","Silver"),

        # Player("Henry", "BAL", 2016, "RB", "Hero"),

        # Player("Chase", "CIN", 2021, "WR", "Platinum"),

    #AFC South
        # Player("Washington","JAX",2023,"WR","Silver"), 
        # Player("Rodriguez","JAX",2023,"RB","Bronze"),

    #AFC West

        # Player("Kelce","KC",2013,"TE","Platinum"),


    #NFC East
        # Player("Pickens","DAL",2022,"WR","Platinum"),
        # Player("Flournoy","DAL",2024,"WR","Silver"),

        # Player("Johnson","NYG",2024,"TE","Silver"),
        

    #NFC North

        # Player("Murray","MIN",2019,"QB","Silver"),

        # Player("Pacheco","DET",2022,"RB","Silver"),
        # Player("St. Brown","DET",2021,"WR","Platinum"),
        Player("Goff","DET",2016,"QB","Hero"),


        # Player("Monangai","CHI",2025,"RB","Silver"),
        # Player("Burden","CHI",2025,"WR","Silver"),

        # Player("Love","GB",2020,"QB","Gold"),
        # Player("Wicks","GB",2023,"WR","Bronze"),
        # Player("Golden", "GB", 2025, "WR", "Silver"),


    #NFC South
        # Player("Penix","ATL",2024,"QB","Bronze"),
        # Player("London", "ATL", 2022, "WR", "Platinum"),

        # Player("Olave","NO",2022,"WR","Platinum"),
        # Player("Fant", "NO", 2019, "TE", "Bronze"),
        # Player("Etienne", "NO", 2021, "RB", "Hero"),
        Player("Etienne", "NO", 2021, "RB", "Gold"),
        # Player("Johnson", "NO", 2020, "TE", "Hero"),

        # Player("Tucker","TB",2023,"RB","Bronze"),
        # Player("Otton","TB",2022,"TE","Silver"),
        # Player("Gainwell", "TB", 2021, "RB", "Silver"),

    #NFC West
        # Player("Purdy","SF",2022,"QB","Hero"), 
        Player("Pearsall","SF",2024,"WR","Silver"), 
        Player("Tonges","SF",2022,"TE","Silver"), 

        # Player("Jones","ARI",2017,"WR","Bronze"),
        # Player("Allgeier", "ARI", 2022, "RB", "Silver"),
        # Player("McBride", "ARI", 2022, "TE", "Platinum"),
        Player("Brissett", "ARI", 2016, "QB", "Silver"),


        # Player("McIntosh","SEA",2023,"RB","Bronze"),
        # Player("JSN","SEA",2023,"WR","Platinum"),

        # Player("Adams", "LAR", 2014, "WR", "Hero"),
        Player("Williams", "LAR", 2022, "RB", "Platinum"),


    ]

    score,lineup=solve(players)
    print(f"Optimal Score: {score}\nLineup:")
    for pos,p in lineup.items():
        print(f"{pos}: {p.name} ({p.position}, {p.team}, {p.talent} pts)")

    # Draw visual board
    draw_board(lineup)