"""
Data shared between the game file and the extras (filled by make_maze()).
The lists are updated IN PLACE, so `from fire2.state import grid, cost, terrain`
always sees the current maze.
"""
grid = []        # 1 = wall, 0 = open cell
cost = []        # move cost of every cell (None = blocked, e.g. water)
terrain = []     # "road" / "grass" / "mud" / "water" / "fire" for every cell
level = 1        # current level (1 = Easy, 2 = Medium, 3 = Hard with fire)
fire_cells = []  # hidden fire places of this Hard maze (made with the maze, same for all algorithms)
fire_on = set()  # fire cells that are burning right now in the current run
fire_orig = {}   # (x, y) -> (terrain, cost) before the fire lit, to put the fire out again
fire_hits = 0
fire_t0 = {}     # (x, y) -> agent steps walked when that fire lit
fire_spent = set()  # fires that already went out in this run (they do not light again)
custom_ends = None  # (start, goal) cells of that custom maze
custom = None    # (grid, cost, terrain) of the maze made in the Custom Maze editor, or None
reveal = 70      # explored cells shown per second = the Search Visualization Speed slider (ui/hud.py)


def pace():
    """How fast the whole show runs, from the speed slider (70 = normal = 1.0).
    It scales the search reveal, the final-path drawing AND the walking speed of the character."""
    return max(0.15, min(3.0, reveal / 70.0))
