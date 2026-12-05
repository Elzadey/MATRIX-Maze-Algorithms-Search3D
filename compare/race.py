"""
Race mode (feature I.B, changed): all five algorithms run at the same time, each one
in its own COPY of the SAME maze (Part 16: identical walls, terrain and fire, so the
comparison is fair). Pressing A copies the current maze five times, shows the copies
side by side, one per algorithm, each with its own character and its explored tiles,
glowing path and pulsing lights in that algorithm's color (compare/colors.py).
(Part 15 and earlier used five different mazes; Part 16 is fair again.)

Level 3 (Hard): the hidden fire places of the maze are the same for all five
racers (they are chosen once per maze, see fire2/ambush.py), but every racer
meets the fire on its own: it lights up near THAT racer, blocks its road, it
stops and plans a new path from the cell it stands on, and the fire goes out
BURN_STEPS of its own steps later. The search algorithms themselves are not
touched: a racer's burning cells are only blocked while its plan is computed.

The single-algorithm game (keys 1-5) is unchanged; the race lives next to it.
"""
import math
import time as pytime
from contextlib import contextmanager

from panda3d.core import Point3, TextNode, TransparencyAttrib, Vec3, Vec4

from fire2 import state
from fire2.state import grid, cost, terrain
from fire2.textures import apply_tile_texture
from fire2.settings import *          # noqa: F401,F403  (sizes, LEVELS, colors)
from fire2.ambush import IGNITE_DIST, BURN_STEPS
from fire2.search_fx import COL_HEAD
from extras.winner import pick_winner
from .colors import ALGO_ORDER, ALGO_COLORS, algo_rgb


def algo_t(name):
    c = algo_rgb(name)
    return (c[0], c[1], c[2], 1)

RACE_GAP = 3                        # empty cells between two side-by-side mazes


def mix(col, other, k):
    """col mixed towards `other` by k (for lighter explored tiles / halos)."""
    return Vec4(col.x + (other.x - col.x) * k, col.y + (other.y - col.y) * k,
                col.z + (other.z - col.z) * k, col.w)


def _snapshot():
    """Copy of the shared maze data (so the single-run maze can be restored)."""
    return dict(g=[r[:] for r in state.grid], c=[r[:] for r in state.cost],
                t=[r[:] for r in state.terrain], fire=list(state.fire_cells))


@contextmanager
def use_maze(a):
    """Make racer `a`'s maze the current one (the shared lists are changed IN PLACE, so
    Amira's search functions, which read grid / cost, search that maze), then restore."""
    keep = (state.grid[:], state.cost[:], state.terrain[:])
    state.grid[:], state.cost[:], state.terrain[:] = a["g"], a["c"], a["ter"]
    try:
        yield
    finally:
        state.grid[:], state.cost[:], state.terrain[:] = keep


def _snapshot_named():
    sn = _snapshot()
    return dict(g=sn["g"], c=sn["c"], ter=sn["t"], fire_cells=sn["fire"])


class RaceMixin:
    def race_legend(self):
        """While racing, the legend describes the race (paths are per-algorithm colors,
        not the single orange line). update_legend() restores the normal one after."""
        for c in list(self.legend.getChildren()):
            c.removeNode()
        from panda3d.core import TextNode as _TN
        from direct.gui.OnscreenText import OnscreenText as _OT
        lines = [("RACE: the same maze for all five", T_YELLOW),
                 ("BFS blue | DFS pink | UCS orange", algo_t("BFS")),
                 ("Greedy green | A* violet: racer + path colors", algo_t("A*"))]
        if LEVELS[state.level]["show_numbers"]:
            lines += [("Road = cost 1", T_ROAD), ("Grass = cost 2", T_GRASS),
                      ("Mud = cost 5", T_MUD), ("Water = cost 3", T_WATER)]
            if LEVELS[state.level].get("fire_rate", 0) > 0:
                lines += [("Fire = lights near each racer, blocked", T_FIRE)]
        for i, (txt, col) in enumerate(lines):
            _OT(text=txt, parent=self.legend, align=_TN.ALeft,
                pos=(0.04, 0.22 + i * 0.065), scale=0.045, fg=col,
                shadow=(0, 0, 0, 1), bg=(0, 0, 0, 0.45))

    # ------------------------------------------------------ setup / teardown
    def build_racer(self, parent, shirt):
        """The cute 3D girl (extras/girl.py), her dress in the algorithm's color."""
        from extras.girl import build_girl
        root = parent.attachNewNode("racer")
        g = build_girl(self, root, shirt)
        return dict(root=root, vis=g["vis"], legs=g["legs"], arms=g["arms"], t=0.0)

    def build_race_world(self, a):
        """The static maze of one racer: floor tiles with terrain colors, wall blocks,
        start / goal tiles and a colored base plate with the algorithm's name."""
        ox = a["ox"]
        root = self.race_root.attachNewNode("maze_" + a["name"])
        col = ALGO_COLORS[a["name"]]
        # colored base plate under this maze
        self.box(root, (ox + (W - 1) / 2, (H - 1) / 2, -0.22), (W + 0.7, H + 0.7, 0.14),
                 mix(col, Vec4(0, 0, 0, 1), 0.55))
        if THEME == "clean":
            pal, floors = CLEAN_TERRAIN, CLEAN_FLOOR
        elif THEME == "pastel":
            pal, floors = PASTEL_TERRAIN, PASTEL_SAND
        else:
            pal = dict(mud=COL_MUD, grass=COL_GRASS, water=COL_WATER)
            floors = None
        a["tile_nodes"], a["tile_base"] = {}, {}
        for y in range(H):
            for x in range(W):
                if a["g"][y][x] == 1:
                    self.box(root, (ox + x, y, 0.55), (1, 1, 1.1), COL_WALL)
                    self.box(root, (ox + x, y, 1.12), (1, 1, 0.04), COL_WALL_TOP)
                    continue
                kind = a["ter"][y][x]
                if floors is not None:
                    tcol = C(*floors[(x + y) % 2])
                else:
                    tcol = COL_CREAM_A if (x + y) % 2 == 0 else COL_CREAM_B
                if kind in pal:
                    tcol = pal[kind]
                if (x, y) == START:
                    tcol = COL_GREEN
                if (x, y) == GOAL:
                    tcol = COL_GOLD
                z = -0.09 if kind == "water" else -0.05
                t = self.box(root, (ox + x, y, z), (0.96, 0.96, 0.1), tcol)
                if kind in ("grass", "water", "mud") and (x, y) not in (START, GOAL):
                    apply_tile_texture(t, kind, x, y)          # Part 15
                if kind == "mud":
                    self.mud_decor(root, ox + x, y, tcol)
                a["tile_nodes"][(x, y)] = t
                a["tile_base"][(x, y)] = tcol
        # goal marker (the little chest, like the main game)
        g = root.attachNewNode("goal")
        g.setPos(ox + GOAL[0], GOAL[1], 0)
        self.box(g, (0, 0, 0.2), (0.5, 0.35, 0.3), C(150, 95, 40))
        self.box(g, (0, 0, 0.4), (0.52, 0.37, 0.12), COL_GOLD)
        self.ball(g, (0, 0.19, 0.3), 0.1, COL_GOLD)
        # flat name label above the maze (readable from the race camera)
        tn = TextNode("race_lbl")
        tn.setText(a["name"])
        tn.setAlign(TextNode.ACenter)
        tn.setTextColor(col.x, col.y, col.z, 1)
        tn.setShadow(0.05, 0.05)
        tn.setShadowColor(0, 0, 0, 1)
        holder = root.attachNewNode("lbl_holder")
        holder.setPos(ox + (W - 1) / 2, H + 0.7, 0.16)
        holder.setP(-90)
        holder.setScale(1.6)
        txt = holder.attachNewNode(tn)
        txt.setZ(-0.33)
        txt.setLightOff()
        a["label"] = tn
        return root

    def start_race(self):
        """A = race all: five copies of the SAME maze side by side, one per algorithm, all at once."""
        self.clear_run()                       # also ends a previous race (hook)
        self.reset_fire()                      # single-run fire hidden again (no-op mid-game)
        self.results.clear()
        self.show_table()                      # the old results card goes away with them
        self.results_source = "race"            # Part 8: the dashboard says where the numbers came from
        self.hide_dashboard()
        self.race_prev_mode = self.S["mode"] if self.S["mode"] != "race" else "heli"
        self.S["mode"] = "race"
        self.S["phase"] = "race"
        self.hero.hide()                       # the five racers take over
        self.goal.hide()
        if self.world:                         # the single-run maze is hidden during the race
            self.world.hide()
        if self.labels:
            self.labels.hide()
        if getattr(self, "fire_root", None):
            self.fire_root.hide()
        self.race_root = self.render.attachNewNode("race")
        self.race_pulses = set()
        keep = _snapshot()                     # the maze of the single game, restored below
        keep_state = (list(state.fire_cells), set(state.fire_on), dict(state.fire_orig),
                      dict(state.fire_t0), set(state.fire_spent))
        agents = []
        try:
            for i, name in enumerate(ALGO_ORDER):
                ox = i * (W + RACE_GAP)
                # Part 16: every algorithm gets its OWN COPY of the SAME maze (the one on the main
                # screen): same walls, terrain, start / exit and, on Hard, the same fire places.
                state.grid[:] = [r[:] for r in keep["g"]]
                state.cost[:] = [r[:] for r in keep["c"]]
                state.terrain[:] = [r[:] for r in keep["t"]]
                state.fire_cells = list(keep["fire"])
                a = dict(name=name, ox=ox, phase="search", i=0, pi=0, idx=1, t=0.0,
                         walked=[START], nodes=0, ms=0.0, replans=0, wc=0,
                         burning=set(), orig={}, t0={}, spent=set(), flames={},
                         tiles=[], markers=[], pulses=[], cur=None,
                         **_snapshot_named())
                a["root"] = self.build_race_world(a)
                with use_maze(a):
                    t0 = pytime.perf_counter()
                    a["path"], a["order"] = self.plan_from(name, START)
                    a["ms"] += (pytime.perf_counter() - t0) * 1000
                a["nodes"] = len(a["order"])
                r = self.build_racer(a["root"], ALGO_COLORS[name])
                r["root"].setPos(ox + START[0], START[1], 0)
                a["racer"] = r
                agents.append(a)
        finally:                               # always give the single game its maze back
            state.grid[:], state.cost[:], state.terrain[:] = keep["g"], keep["c"], keep["t"]
            (state.fire_cells, state.fire_on, state.fire_orig,
             state.fire_t0, state.fire_spent) = keep_state
        self.race = dict(agents=agents, clock=0.0)
        self.race["sched"] = self.race_fire_schedule(agents)
        self.race_legend()
        self.race_camera()
        self.status.setText("RACE! The same maze for all five, one algorithm in each")

    def end_race(self):
        """Remove everything the race drew (called from clear_run in the game file)."""
        if not getattr(self, "race", None):
            return
        for a in self.race["agents"]:
            for cell in list(a["flames"]):
                self.race_deflame(a, *cell)
        for f in [f for f in self.fires if f.get("race")]:   # safety: no race fire survives
            f["core"].removeNode()
            f["glow"].removeNode()
            for t in f["t"]:
                t["n"].removeNode()
        self.fires[:] = [f for f in self.fires if not f.get("race")]
        self.pulses[:] = [p for p in self.pulses if id(p[0]) not in self.race_pulses]
        self.race_root.removeNode()
        self.race = None
        for n in (self.world, self.labels, getattr(self, "fire_root", None)):
            if n:
                n.show()                       # the single-run maze comes back
        self.hero.show()
        self.goal.show()
        if self.S["mode"] == "race":
            self.S["mode"] = getattr(self, "race_prev_mode", "heli")
            self.set_mode(self.S["mode"])
        self.update_legend()                   # back to the normal (single-run) legend

    def race_camera(self):
        """Wide helicopter view over all five mazes (re-applied every frame)."""
        cx = (4 * (W + RACE_GAP) + (W - 1)) / 2
        cy = (H - 1) / 2
        width = 4 * (W + RACE_GAP) + W + 2
        height = H + 4
        self.camLens.setFov(40)
        fov = self.camLens.getFov()
        th = math.tan(math.radians(fov.x / 2))
        tv = math.tan(math.radians(fov.y / 2))
        if getattr(self, "dash_visible", False):
            # dashboard open: fit the whole strip in the left half of the screen
            d = max(width / 0.52 / (2 * th), (height / 2) / tv) * 1.04
            cx = cx - width / 2 + 0.52 * (2 * d * th)
        else:
            d = max((width / 2) / th, (height / 2) / tv) * 1.04
        self.camera.setPos(cx, cy - d * 0.34, d * 0.94)
        self.camera.lookAt(Point3(cx, cy + 1.2, 0))

    # ------------------------------------------------------ drawing helpers
    def race_tile(self, a, x, y, col, alpha=215):
        """An explored cell of this racer (glows, see fire2/search_fx.py) + its bright head."""
        t = self.explore_tile(a["root"], a["ox"] + x, y, col, alpha / 255)
        a["tiles"].append(t)
        self.set_head(a["name"], a["root"], a["ox"] + x, y, mix(ALGO_COLORS[a["name"]],
                                                                 Vec4(1, 1, 1, 1), 0.7))

    def race_glow_line(self, a, p, q):
        col = ALGO_COLORS[a["name"]]
        (x1, y1), (x2, y2) = p, q
        cx, cy = a["ox"] + (x1 + x2) / 2, (y1 + y2) / 2
        sx, sy = abs(x2 - x1), abs(y2 - y1)
        halo = self.box(a["root"], (cx, cy, 0.1), (sx + 0.3, sy + 0.3, 0.03),
                        mix(col, Vec4(1, 1, 1, 1), 0.15))
        halo.setTransparency(TransparencyAttrib.MAlpha)
        halo.setAlphaScale(0.4)
        halo.setLightOff()
        halo.setDepthWrite(False)
        core = self.box(a["root"], (cx, cy, 0.13), (sx + 0.1, sy + 0.1, 0.05), col)
        core.setLightOff()
        a["markers"] += [halo, core]

    def race_glow_orb(self, a, x, y, idx, end=False):
        col = ALGO_COLORS[a["name"]]
        halo = self.ball(a["root"], (a["ox"] + x, y, 0.28), 0.75 if end else 0.62,
                         mix(col, Vec4(1, 1, 1, 1), 0.2))
        halo.setTransparency(TransparencyAttrib.MAlpha)
        halo.setAlphaScale(0.5)
        halo.setLightOff()
        halo.setDepthWrite(False)
        core = self.ball(a["root"], (a["ox"] + x, y, 0.28), 0.4 if end else 0.3,
                         mix(col, Vec4(1, 1, 1, 1), 0.45) if end else col)
        core.setLightOff()
        a["markers"] += [halo, core]
        p = (core, halo, core.getScale().x, halo.getScale().x, idx)
        self.pulses.append(p)
        a["pulses"].append(p)
        self.race_pulses.add(id(core))

    def race_add_path_piece(self, a, i):
        path = a["path"]
        if i > 0:
            self.race_glow_line(a, path[i - 1], path[i])
        last = len(path) - 1
        if i == 0 or i == last or i % 2 == 0:
            self.race_glow_orb(a, *path[i], i, end=(i in (0, last)))

    def race_clear_marks(self, a):
        for n in a["tiles"] + a["markers"]:
            n.removeNode()
        a["tiles"].clear()
        a["markers"].clear()
        gone = {id(p[0]) for p in a["pulses"]}      # removed orbs must stop pulsing
        self.pulses[:] = [p for p in self.pulses if id(p[0]) not in gone]
        self.race_pulses.difference_update(gone)
        a["pulses"].clear()

    # ------------------------------------------------------ fire (level 3)
    def race_flame(self, a, x, y):
        """Reuses the scenery fire look at this racer's offset; the flames move in fire_task."""
        self.flame(a["ox"] + x, y, parent=self.race_root, big=1.8)   # scenery.py flame(): the race hides the
                                               # single-run fire group, so these live in the race
        self.fires[-1]["race"] = True
        a["flames"][(x, y)] = (x, y)
        a["tile_nodes"][(x, y)].setColor(CLEAN_TERRAIN["fire"] if THEME == "clean"
                                         else COL_FIRE)

    def race_deflame(self, a, x, y):
        a["flames"].pop((x, y), None)
        keep = []
        for f in self.fires:
            if f.get("race") and f["x"] == a["ox"] + x and f["y"] == y:
                f["core"].removeNode()       # actually remove the fire, not just its motion
                f["glow"].removeNode()
                for t in f["t"]:
                    t["n"].removeNode()
            else:
                keep.append(f)
        self.fires[:] = keep
        t = a["tile_nodes"].get((x, y))
        if t:
            t.setColor(a["tile_base"][(x, y)])

    BURN_SECONDS = 9.0          # Part 16: a race fire burns this long, on the shared race clock

    def race_fire_schedule(self, agents):
        """Part 16: ONE fire schedule for the whole race: the same cells light up at the same
        moments on all five boards and go out together (fair comparison). The moments follow a
        reference walker on the A* path (the lights come on a few cells ahead of it), one fire at a time."""
        cells = list(agents[0]["fire_cells"])
        if not cells:
            return []
        ref = [a for a in agents if a["name"] == "A*"][0]["path"]
        pace = max(0.2, state.pace())
        cum, t = [], 0.0
        for (x, y) in ref:
            t += state.cost[y][x] / BASE_SPEED / pace if state.cost[y][x] else 0
            cum.append(t)
        # the moment a racer starts walking (search + path drawing finish): the middle one of the five
        starts = sorted(len(a["order"]) / max(1.0, state.reveal) +
                        len(a["path"]) / max(1.0, PATH_REVEAL_RATE * pace) for a in agents)
        walk0 = starts[len(starts) // 2]

        def where(c):
            return min(range(len(ref)), key=lambda i: abs(ref[i][0] - c[0]) + abs(ref[i][1] - c[1]))
        cells.sort(key=where)
        sched, prev_off = [], 0.0
        for c in cells:
            i = where(c)
            on = max(walk0 + (cum[max(0, i - 4)] if cum else 0), prev_off + 0.5)
            sched.append((c, on, on + self.BURN_SECONDS))
            prev_off = on + self.BURN_SECONDS
        return sched

    def race_fire_sync(self, a):
        """Lights / puts out this board's fires from the shared race clock."""
        now = self.race["clock"]
        for (c, on, off) in self.race["sched"]:
            if on <= now < off:
                if c not in a["burning"] and c not in a["spent"]:
                    a["burning"].add(c)
                    self.race_flame(a, *c)
            elif now >= off and c in a["burning"]:
                a["burning"].discard(c)
                a["spent"].add(c)
                self.race_deflame(a, *c)

    def race_fire_check(self, a):
        """A racer arrived on a cell: True = the next cell of its road is burning, the racer
        stops and plans a new path from the cell it stands on."""
        self.race_fire_sync(a)
        cur = a["path"][a["idx"] - 1]
        # Part 17: replan only when the NEXT cell of the path is burning
        if a["idx"] < len(a["path"]) and a["path"][a["idx"]] in a["burning"]:
            a["phase"], a["t"], a["cur"] = "fire", 0.0, cur
            return True
        return False

    def race_plan(self, a, start):
        """Plan in the racer's own maze with its burning cells blocked
        (Amira's algorithms, untouched)."""
        with use_maze(a):
            saved = []
            for (x, y) in a["burning"]:
                saved.append((x, y, a["c"][y][x]))
                a["c"][y][x] = None
            try:
                t0 = pytime.perf_counter()
                path, order = self.plan_from(a["name"], start)
                a["ms"] += (pytime.perf_counter() - t0) * 1000
            finally:
                for x, y, c in saved:
                    a["c"][y][x] = c
        return path, order

    def race_replan(self, a):
        """Fire blocks the road: plan a new path from the cell the racer stands on."""
        a["path"], a["order"] = self.race_plan(a, a["cur"])
        self.race_clear_marks(a)
        a["nodes"] += len(a["order"])
        a["replans"] += 1
        a.update(i=0, pi=0, idx=1, phase="search")

    # ------------------------------------------------------ per-frame update
    def update_race(self, dt):
        S = self.S
        done = 0
        self.race["clock"] += dt
        for a in self.race["agents"]:
            if a["fire_cells"] and a["phase"] != "done":
                self.race_fire_sync(a)         # same fires, same moments, on all five boards
            ph = a["phase"]
            col = ALGO_COLORS[a["name"]]
            if ph == "search":
                order = a["order"]
                pale = mix(col, Vec4(1, 1, 1, 1), 0.45)
                for _ in range(max(1, int(state.reveal * dt))):
                    if a["i"] < len(order):
                        x, y = order[a["i"]]
                        a["i"] += 1
                        self.race_tile(a, x, y, pale)
                if a["i"] >= len(order):
                    a["pi"] = 0
                    a["phase"] = "mark"
                    self.clear_head(a["name"])
            elif ph == "mark":
                path = a["path"]
                for _ in range(max(1, int(PATH_REVEAL_RATE * state.pace() * dt))):
                    if a["pi"] < len(path):
                        self.race_add_path_piece(a, a["pi"])
                        a["pi"] += 1
                if a["pi"] >= len(path):
                    a["phase"] = "walk"
            elif ph == "fire":                 # stopped, fire ahead: replan from here
                a["t"] += dt
                if a["t"] >= 1.0:
                    self.race_replan(a)
            elif ph == "walk":
                path = a["path"]
                r = a["racer"]
                if a["idx"] < len(path):
                    tx, ty = path[a["idx"]]
                    p = r["root"].getPos()
                    gx, gy = a["ox"] + tx, ty
                    d = Vec3(gx - p.x, gy - p.y, 0)
                    dist = d.length()
                    speed = BASE_SPEED / a["c"][ty][tx] * state.pace()
                    if dist > 1e-3:
                        yaw = math.degrees(math.atan2(-d.x, d.y))
                        diff = (yaw - r["root"].getH() + 180) % 360 - 180
                        r["root"].setH(r["root"].getH() + diff * min(1, 14 * dt))
                    step = speed * dt
                    stopped = False
                    if dist <= step:
                        r["root"].setPos(gx, gy, 0)
                        a["idx"] += 1
                        a["walked"].append((tx, ty))
                        a["wc"] += a["c"][ty][tx]
                        if a["fire_cells"] and self.race_fire_check(a):
                            stopped = True
                    else:
                        d.normalize()
                        r["root"].setPos(p.x + d.x * step, p.y + d.y * step, 0)
                    if stopped:                # fire ahead: stand still, replan soon
                        for q in r["legs"] + r["arms"]:
                            q.setP(0)
                        r["vis"].setZ(0)
                    else:
                        r["t"] += dt * (speed / BASE_SPEED + 0.4) * 7
                        sw = math.sin(r["t"]) * 35
                        for i in range(2):
                            sgn = 1 if i == 0 else -1
                            r["legs"][i].setP(sw * sgn)
                            r["arms"][i].setP(-sw * sgn)
                        r["vis"].setZ(abs(math.sin(r["t"])) * 0.05)
                else:
                    a["phase"] = "done"
                    for q in r["legs"]:
                        q.setP(0)
                    for q in r["arms"]:
                        q.setP(-150)               # arms up: she made it
                    r["vis"].setZ(0)
                    self.spawn_confetti(a["ox"] + GOAL[0], GOAL[1], 80)   # extras/victory.py
                    self.results[a["name"]] = (a["wc"], len(a["walked"]) - 1,
                                               a["nodes"], a["ms"])
                    a["label"].setText(f"{a['name']}   cost {a['wc']}")
                    self.play("win")
                    self.status.setText(f"{a['name']} finished! cost = {a['wc']}")
            if a["phase"] == "done":
                done += 1
        if done == len(self.race["agents"]) and S["phase"] != "race_done":
            S["phase"] = "race_done"
            self.show_table()
            self.show_dashboard()
            win = pick_winner(self.results)        # extras/winner.py: winner + optimality
            wa = [x for x in self.race["agents"] if x["name"] == win][0]
            self.spawn_confetti(wa["ox"] + GOAL[0], GOAL[1], 200)
            self.play("victory")
            # Part 8: the dashboard is already open with the winner line, and in a race
            # no "optimal solution" card is shown here (the dashboard has the optimality).
            best = min(self.results, key=lambda k: (self.results[k][0], self.results[k][2]))
            self.status.setText(f"Race over! Lowest cost: {best} | D dashboard | A race again")
        self.race_camera()
