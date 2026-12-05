"""
Settings of the game: sizes, levels, themes and all colors.
Change the numbers / colors here - no need to touch the game code.
"""
from panda3d.core import Vec4

W, H = 17, 17                 # keep odd numbers
MUD_COST = 5
WATER_COST = 3        # Part 15: water is walkable, costs more than grass and less than mud
REVEAL_RATE = 70              # explored cells shown per second
PATH_REVEAL_RATE = 25         # final-path cells shown per second

# ------------------------------------------------------------ levels
# Easy   = the original simple maze (only road + mud, no numbers on tiles).
# Medium = terrain types: road 1 / grass 2 / water 3 / mud 5, cost numbers on tiles.
LEVEL_EASY, LEVEL_MEDIUM, LEVEL_HARD = 1, 2, 3
LEVELS = {
    LEVEL_EASY: dict(name="Easy", mud_rate=0.22, grass_rate=0.0, water_rate=0.0,
                     extra_openings=18, show_numbers=False, ready=True),
    LEVEL_MEDIUM: dict(name="Medium", mud_rate=0.12, grass_rate=0.18, water_rate=0.07,
                       extra_openings=18, show_numbers=True, ready=True),
    # Hard = Medium + FIRE. Fire is an obstacle (like water): the agent can never step on it.
    # fire_rate = share of open cells that burn, fire_on_path = how many fire tiles are put
    # directly ON the shortest road so every algorithm is forced to find another route.
    # Fire is created together with the maze, so it stays FIXED while you run the 5 algorithms
    # on the same maze (fair comparison). Press N for a new maze = new fire places.
    LEVEL_HARD: dict(name="Hard", mud_rate=0.12, grass_rate=0.15, water_rate=0.05,
                     fire_rate=0.07, fire_on_path=2,
                     ambush=True,        # fire lights up DURING the run (see ambush.py)
                     extra_openings=18, show_numbers=True, ready=True),
}
TERRAIN_COST = {"road": 1, "grass": 2, "mud": MUD_COST, "water": WATER_COST, "fire": None}   # None = blocked
BASE_SPEED = 3.5

DEFAULT_START, DEFAULT_GOAL = (1, 1), (W - 2, H - 2)
START, GOAL = DEFAULT_START, DEFAULT_GOAL


def set_endpoints(start, goal):
    """Part 7: move the start / exit (custom maze editor). START and GOAL were copied into
    several modules by `from ... import`, so every copy is updated here, in one place."""
    import sys
    start, goal = tuple(start), tuple(goal)
    for m in list(sys.modules.values()):
        top = (getattr(m, "__name__", "") or "").split(".")[0]
        if top not in ("fire2", "compare", "extras", "ui", "maze_search_panda3d", "__main__"):
            continue
        for name, new in (("START", start), ("GOAL", goal)):
            if isinstance(getattr(m, name, None), tuple):
                setattr(m, name, new)
CAM_H = (max(W, H) + 2) * 2.45


def C(r, g, b, a=255):
    """Color from 0-255 values."""
    return Vec4(r / 255, g / 255, b / 255, a / 255)


COL_GREEN = Vec4(0.1, 0.8, 0.2, 1)
COL_GOLD = Vec4(1, 0.82, 0.1, 1)
COL_CYAN = Vec4(0.1, 0.9, 0.95, 1)
COL_RED = Vec4(0.9, 0.1, 0.1, 1)
COL_BLACK = Vec4(0, 0, 0, 1)
COL_PEACH = Vec4(1, 0.8, 0.65, 1)
COL_AZURE = Vec4(0.15, 0.55, 0.95, 1)
COL_EXPLORED = C(130, 190, 228, 215)   # pale light blue: nodes visited during the search
COL_PATH = C(250, 230, 60, 255)        # (old yellow path, not used any more)
COL_GLOW_LINE = C(240, 135, 100)       # final path: glowing line
COL_GLOW_HALO = C(255, 150, 105, 95)
COL_ORB = C(255, 228, 150)             # pulsing light on the path
COL_ORB_END = C(232, 100, 88)          # first / last pulse (start & goal of the path)
COL_ORB_HALO = C(255, 175, 95, 80)
COL_GRASS = C(150, 215, 95)            # grass TERRAIN tile (level 2), brighter than the hedges

# Look of the maze environment:
#   "pastel" = colored clay blocks, sand floor, teal water, soft sky background
#   "garden" = grass hedges with flowers (previous look)
THEME = "clean"
#   "clean"  = thin slate-blue walls, cream tiled floor, dark background (default)
HELI_TILT = 0.45          # helicopter camera: 0 = straight down, ~0.45 = slightly tilted view
WALL_T = 0.26             # thickness of the thin inner walls (cells are 1.0 wide)
WALL_H = 1.1              # wall height
COL_WALL = C(78, 106, 152)
COL_WALL_TOP = C(100, 130, 175)
CLEAN_FLOOR = [(244, 240, 230), (240, 236, 226)]
CLEAN_TERRAIN = dict(mud=C(139, 98, 62), grass=C(165, 206, 128), water=C(55, 150, 205),
                     fire=C(150, 52, 20))
COL_FIRE = C(150, 52, 20)
FLAME_COLORS = [C(200, 30, 10), C(255, 120, 10), C(255, 210, 40)]
FIRE_CORE = C(255, 140, 20)            # ball of fire in the middle of a fire tile
FIRE_GLOW = C(255, 90, 20, 70)         # soft halo around it


def FIRE_RAMP(p):
    """Flame color while rising (p 0 = bottom, 1 = top): yellow -> orange -> dark red."""
    if p < 0.4:
        k = p / 0.4
        return C(255, int(225 - 85 * k), int(60 - 40 * k))
    k = (p - 0.4) / 0.6
    return C(int(255 - 70 * k), int(140 - 120 * k), 10)


COL_NAVY = (26 / 255, 30 / 255, 44 / 255)

# pastel look: wall block colors with their weights (sage green / cream / terracotta)
PASTEL_WALLS = [((150, 176, 138), 40), ((238, 224, 186), 35), ((200, 118, 78), 25)]
PASTEL_SAND = [(236, 222, 190), (228, 213, 180), (241, 229, 200)]
PASTEL_TERRAIN = dict(mud=C(158, 104, 64), grass=C(172, 206, 132), water=C(55, 185, 185),
                      fire=C(70, 30, 20))
SKY_TOP, SKY_BOTTOM = (0.69, 0.63, 0.82, 1), (0.96, 0.82, 0.73, 1)

# garden look: grass hedges + flowers on a cream ground
COL_MEADOW = C(38, 92, 48)             # ground around the maze
COL_HEDGE = C(62, 138, 44)
COL_HEDGE_TOP = C(105, 180, 60)
HEDGE_TUFTS = (C(48, 118, 38), C(88, 160, 52), C(130, 200, 70))
COL_PETAL = C(255, 255, 250)
COL_POLLEN = C(255, 185, 40)
COL_CREAM_A = C(247, 243, 205)
COL_CREAM_B = C(236, 232, 190)
COL_MUD = C(120, 80, 40)
COL_WATER = C(70, 140, 230)


T_YELLOW = (1, 0.9, 0.2, 1)
T_GRAY = (0.8, 0.8, 0.8, 1)
T_LIME = (0.4, 1, 0.3, 1)
T_RED = (1, 0.3, 0.3, 1)
T_WHITE = (1, 1, 1, 1)
T_SKY = (0.49, 0.79, 0.92, 1)
T_GLOW = (1, 0.62, 0.42, 1)
T_ROAD = (0.85, 0.85, 0.9, 1)
T_GRASS = (0.45, 0.85, 0.35, 1)
T_MUD = (0.8, 0.52, 0.25, 1)
T_WATER = (0.35, 0.6, 1, 1)
T_FIRE = (1, 0.4, 0.1, 1)
