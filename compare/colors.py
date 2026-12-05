"""
One color per algorithm, shared by the race mode and the comparison dashboard,
so an algorithm always has the same color everywhere (its racer, its explored
tiles, its path, its bar in the charts).
"""
from fire2.settings import C

ALGO_ORDER = ["BFS", "DFS", "UCS", "Greedy", "A*"]

ALGO_COLORS = {
    "BFS":    C(80, 200, 240),    # sky blue
    "DFS":    C(235, 90, 200),    # pink
    "UCS":    C(250, 170, 40),    # orange
    "Greedy": C(120, 220, 90),    # green
    "A*":     C(175, 120, 240),   # violet
}


def algo_rgb(name, k=1.0):
    """(r, g, b, a) 0-1 tuple for text / 2D gui, k darkens or lightens it."""
    c = ALGO_COLORS[name]
    return (min(1, c.x * k), min(1, c.y * k), min(1, c.z * k), 1)


# The data structure each algorithm uses to pick the next cell (shown in the results table)
STRUCTURE = {
    "BFS":    "Queue (FIFO)",
    "DFS":    "Stack (LIFO)",
    "UCS":    "Priority Queue (g)",
    "Greedy": "Priority Queue (h)",
    "A*":     "Priority Queue (g+h)",
}
