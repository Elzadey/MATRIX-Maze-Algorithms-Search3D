"""
Fire that appears DURING the run (level 3 / Hard).

  * When a Hard maze is made, choose() picks the fire places ONCE and hides them: one "ambush"
    cell on the road that all five algorithms plan to walk (so every algorithm meets it), plus a
    few extra fire cells. At the start of a run there is NO fire anywhere.
  * While the agent walks, a fire cell lights up when the agent gets within IGNITE_DIST cells of
    it. When the NEXT cell of its path is burning, the agent stops, and plans a NEW path from the cell it
    is standing on (not from the start) to the goal, with the same algorithm.
  * The fire does not stay: BURN_STEPS agent steps after it lit (a short while after the agent
    changed its route) it goes out, the tile is normal and walkable again and the flames are gone.
  * Same maze = same fire places and same trigger rule for all 5 algorithms. Before every run
    the fire is put out again (reset_fire), so each algorithm starts from the same clean maze.
    Only a new maze (N) gives new fire places.
"""
import random
from collections import deque

from . import state
from .settings import W, H, START, GOAL

IGNITE_DIST = 2        # fire lights up when the agent is this close (Manhattan distance)
BURN_STEPS = 8          # the fire goes out this many agent steps after it lit (then it is gone for good)
MAX_AMBUSH = 2          # fire cells put on the algorithms' routes
EXTRA_FIRE = 2         # extra fire cells besides the ambush cell


def _reachable(blocked):
    """Goal reachable from START when the cells in `blocked` are fire?"""
    g, c = state.grid, state.cost
    seen, q = {START}, deque([START])
    while q:
        x, y = q.popleft()
        if (x, y) == GOAL:
            return True
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (x + dx, y + dy)
            nx, ny = n
            if (0 <= nx < W and 0 <= ny < H and g[ny][nx] == 0 and c[ny][nx] is not None
                    and n not in blocked and n not in seen):
                seen.add(n)
                q.append(n)
    return False


def _far(cell):
    return (abs(cell[0] - START[0]) + abs(cell[1] - START[1]) > 4
            and abs(cell[0] - GOAL[0]) + abs(cell[1] - GOAL[1]) > 4)


def choose(plan_from, names):
    """Pick the hidden fire places for the maze that was just made (called once per maze)."""
    state.fire_cells, state.fire_on, state.fire_orig = [], set(), {}
    state.fire_t0, state.fire_spent = {}, set()
    paths = {n: plan_from(n, START)[0] for n in names}
    # Ambush cells: a cell on the middle part of the paths (reachable goal even when blocked).
    # The first one is the cell the most algorithms walk through (ideally all 5); a second
    # one is added for the algorithms the first one misses, so every algorithm meets fire.
    cands = {c for p in paths.values() for c in p if _far(c)}
    mid = {}
    for cell in cands:
        pos = {n: p.index(cell) / (len(p) - 1) for n, p in paths.items() if cell in p}
        pos = {n: q for n, q in pos.items() if 0.2 <= q <= 0.8}
        if pos:
            mid[cell] = pos
    fire, missing = [], set(paths)
    for _ in range(MAX_AMBUSH):
        if not missing:
            break
        best = None
        for cell, pos in mid.items():
            if cell in fire or not _reachable(set(fire) | {cell}):
                continue
            gain = len(missing & set(pos))
            if gain == 0:
                continue
            avg = sum(pos.values()) / len(pos)
            key = (gain, -abs(avg - 0.45), cell)
            if best is None or key > best[0]:
                best = (key, cell)
        if best is None:
            break
        fire.append(best[1])
        missing -= set(mid[best[1]])
    if not fire:
        return
    n_amb = len(fire)
    open_cells = [(x, y) for y in range(H) for x in range(W)
                  if state.grid[y][x] == 0 and (x, y) not in (START, GOAL) and (x, y) not in fire
                  and state.cost[y][x] is not None and _far((x, y))]
    random.shuffle(open_cells)
    for cell in open_cells:
        if len(fire) >= n_amb + EXTRA_FIRE:
            break
        if _reachable(set(fire) | {cell}):
            fire.append(cell)
    state.fire_cells = fire


def ignite_near(cell, steps=0):
    """Light every hidden fire cell within IGNITE_DIST of `cell`. Returns the new ones.
    `steps` = how many steps the agent has walked so far (used to time when the fire goes out)."""
    new = []
    if state.fire_on:                       # ONE fire at a time (like the original game):
        return new                          # the next one can only light after this one is out
    near = [(abs(x - cell[0]) + abs(y - cell[1]), (x, y)) for (x, y) in state.fire_cells
            if (x, y) not in state.fire_spent
            and abs(x - cell[0]) + abs(y - cell[1]) <= IGNITE_DIST]
    for _, (x, y) in sorted(near)[:1]:      # only the nearest one lights up
        state.fire_on.add((x, y))
        state.fire_t0[(x, y)] = steps
        state.fire_orig[(x, y)] = (state.terrain[y][x], state.cost[y][x])
        state.terrain[y][x], state.cost[y][x] = "fire", None
        new.append((x, y))
    return new


def burn_out(steps):
    """Fires that have burned BURN_STEPS agent steps go out: the tile is normal and walkable
    again. Returns the cells that went out."""
    out = [c for c in state.fire_on if steps - state.fire_t0[c] >= BURN_STEPS]
    for (x, y) in out:
        t, c = state.fire_orig.pop((x, y))
        state.terrain[y][x], state.cost[y][x] = t, c
        state.fire_on.discard((x, y))
        state.fire_spent.add((x, y))
    return out


def put_out():
    """Reset the fire before every run (all hidden again). Returns True if the drawing changed."""
    changed = bool(state.fire_orig)
    for (x, y), (t, c) in state.fire_orig.items():
        state.terrain[y][x], state.cost[y][x] = t, c
    state.fire_orig.clear()
    state.fire_on.clear()
    state.fire_t0.clear()
    state.fire_spent.clear()
    return changed


def walked_cost(cells):
    """Cost of the cells already walked. A cell that burns right now has cost None, so its real
    cost (kept in fire_orig) is used: it was walked before the fire lit."""
    tot = 0
    for x, y in cells:
        c = state.cost[y][x]
        if c is None:
            c = state.fire_orig[(x, y)][1]
        tot += c
    return tot


def _cost(path):
    return sum(state.cost[y][x] for x, y in path[1:])


def simulate(plan_from, name):
    """Whole run without drawing (for A = run all): walk, meet fire, replan.
    Returns (cost, steps, nodes, replans)."""
    put_out()
    path, order = plan_from(name, START)
    walked, nodes, replans, i = [START], len(order), 0, 1
    while i < len(path):
        walked.append(path[i])
        burn_out(len(walked) - 1)
        ignite_near(path[i], len(walked) - 1)
        if i + 1 < len(path) and state.cost[path[i + 1][1]][path[i + 1][0]] is None:
            # Part 17: she only replans when the NEXT cell of her path is burning
            path, order = plan_from(name, path[i])
            nodes += len(order)
            replans += 1
            i = 1
        else:
            i += 1
    res = (walked_cost(walked[1:]), len(walked) - 1, nodes, replans)
    put_out()
    return res


class AmbushMixin:
    def reset_fire(self):
        if put_out():
            self.build_world()

    def fire_check(self, S):
        """Called when the agent arrives on a cell. True = fire blocks the way, agent stops."""
        cur = S["path"][S["idx"] - 1]
        steps = len(S["walked"]) - 1
        out = burn_out(steps)                            # old fire goes out (flames removed)
        new = ignite_near(cur, steps)
        if out or new:
            self.build_world()                           # redraws: flames of the burning cells only
        if new:
            self.play("mud")
        # Part 17: she keeps walking while a fire is only somewhere on her path. She stops and
        # replans only when the NEXT cell of her path is burning (she is standing right next to it).
        nxt = S["path"][S["idx"]] if S["idx"] < len(S["path"]) else None
        if nxt is not None and state.cost[nxt[1]][nxt[0]] is None:
            S["phase"], S["t"], S["cur"] = "fire", 0.0, cur
            self.status.setText(f"FIRE next to me! Stopped at {cur} - planning a new path from here")
            return True
        return False

    def fire_replan(self, plan_from, path_cost):
        """Plan again from the cell the agent stands on (same algorithm)."""
        S = self.S
        cur = S["cur"]
        path, order = plan_from(S["name"], cur)
        for n in self.tiles + self.markers:
            n.removeNode()
        self.tiles.clear()
        self.markers.clear()
        self.pulses.clear()
        wc = walked_cost(S["walked"][1:])
        S["nodes"] += len(order)
        S["replans"] += 1
        S["res"] = (wc + path_cost(path), len(S["walked"]) - 1 + len(path) - 1, S["nodes"], S["ms"])
        S.update(path=path, order=order, i=0, idx=1, phase="search")
        self.status.setText(f"{S['name']}: new path from {cur} (replan {S['replans']})")
