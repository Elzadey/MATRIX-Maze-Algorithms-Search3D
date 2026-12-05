"""
Terrain types (added on top of the original maze):
  road cost 1 | grass cost 2 | water cost 3 | mud cost 5 (fire is blocked).
Called by make_maze() with the level settings (LEVELS in settings.py).
"""
import random
from collections import deque

from .settings import W, H, START, GOAL, TERRAIN_COST


def _goal_reachable(g, c):
    """True if the goal can still be reached from the start (water counts as blocked)."""
    seen, q = {START}, deque([START])
    while q:
        x, y = q.popleft()
        if (x, y) == GOAL:
            return True
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if (0 <= nx < W and 0 <= ny < H and g[ny][nx] == 0
                    and c[ny][nx] is not None and (nx, ny) not in seen):
                seen.add((nx, ny))
                q.append((nx, ny))
    return False


def _shortest_path(g, c):
    """Cells of one shortest road from START to GOAL (blocked tiles avoided), or []."""
    parent, q = {START: None}, deque([START])
    while q:
        n = q.popleft()
        if n == GOAL:
            break
        x, y = n
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if (0 <= nx < W and 0 <= ny < H and g[ny][nx] == 0
                    and c[ny][nx] is not None and (nx, ny) not in parent):
                parent[(nx, ny)] = n
                q.append((nx, ny))
    if GOAL not in parent:
        return []
    path, n = [], GOAL
    while n is not None:
        path.append(n)
        n = parent[n]
    return path[::-1]


def _try_fire(g, c, t, x, y):
    """Put fire on (x, y) only if the goal stays reachable. Returns True if placed."""
    old = (t[y][x], c[y][x])
    t[y][x], c[y][x] = "fire", None
    if _goal_reachable(g, c):
        return True
    t[y][x], c[y][x] = old
    return False


def make_terrain(g, cfg):
    """Returns (cost, terrain) grids for the maze g, using the rates of the level cfg."""
    t = [["road"] * W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            if g[y][x] == 0 and (x, y) not in (START, GOAL):
                r = random.random()
                if r < cfg["mud_rate"]:
                    t[y][x] = "mud"
                elif r < cfg["mud_rate"] + cfg["grass_rate"]:
                    t[y][x] = "grass"
                elif r < cfg["mud_rate"] + cfg["grass_rate"] + cfg["water_rate"]:
                    t[y][x] = "water"      # Part 15: water has a cost, it no longer blocks
    c = [[TERRAIN_COST.get(t[y][x], 1) if g[y][x] == 0 else 1 for x in range(W)]
         for y in range(H)]

    # fire (Hard level): blocked tiles. Made ONCE together with the maze, so all algorithms
    # see exactly the same fire. Goal always stays reachable.
    if cfg.get("fire_rate", 0) > 0 and not cfg.get("ambush"):
        # 1) fire right on the shortest road: it is cut and every search must go around
        placed = 0
        for _ in range(cfg.get("fire_on_path", 0) * 6):
            if placed >= cfg.get("fire_on_path", 0):
                break
            path = _shortest_path(g, c)[2:-2]      # keep fire away from start / goal
            if not path:
                break
            x, y = random.choice(path)
            if _try_fire(g, c, t, x, y):
                placed += 1
        # 2) random fire in the rest of the maze
        open_cells = [(x, y) for y in range(H) for x in range(W)
                      if g[y][x] == 0 and (x, y) not in (START, GOAL) and t[y][x] != "fire"
                      and abs(x - START[0]) + abs(y - START[1]) > 2
                      and abs(x - GOAL[0]) + abs(y - GOAL[1]) > 2]
        random.shuffle(open_cells)
        want = round(len(open_cells) * cfg["fire_rate"])
        for x, y in open_cells:
            if want <= 0:
                break
            if t[y][x] != "water" and _try_fire(g, c, t, x, y):
                want -= 1
    return c, t
