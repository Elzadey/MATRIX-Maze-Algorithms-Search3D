"""
Maze Search 3D - Panda3D version        (pip install panda3d)

Run:  python maze_search_panda3d.py
Keep the folders  fire2/  (levels, terrain, look, path effect, fire) and
compare/  (feature I: comparison dashboard + race mode) next to this file.

Levels     : 1 Easy   2 Medium (road 1 / grass 2 / water 3 / mud 5)   3 Hard (Medium + fire, blocked)
Algorithms : 1 BFS | 2 DFS | 3 UCS | 4 Greedy | 5 A*
A = race all: the same maze 5 times side by side, one per algorithm      D = comparison dashboard (charts)
R = replay      N = new maze      L = level menu
Main menu  : Play / Custom Maze / How to Play / Settings / Exit (clickable)      Esc = back / menu
Camera     : H helicopter | T third person | F free roam
             free roam: arrows = move, E/Q = up/down, hold right mouse = look
M = sound on/off      I = mini map on/off      speed slider (bottom-right) = search speed
Colors     : light-blue tiles = nodes explored by the search, glowing orange line = final path
"""
import heapq
import math
import random
import struct
import sys
import wave
import time as pytime
from collections import deque
from pathlib import Path

from panda3d.core import (
    loadPrcFileData, AmbientLight, DirectionalLight, Filename, Geom, GeomNode,
    GeomTriangles, GeomVertexData, GeomVertexFormat, GeomVertexWriter,
    NodePath, Point3, TextNode, TransparencyAttrib, Vec3, Vec4, AntialiasAttrib,
)

loadPrcFileData("", "window-title Maze Search 3D")
loadPrcFileData("", "framebuffer-multisample 1")
loadPrcFileData("", "multisamples 4")
loadPrcFileData("", "sync-video 1")

from direct.showbase.ShowBase import ShowBase
from direct.gui.OnscreenText import OnscreenText
from direct.gui.DirectGui import DirectFrame, DirectButton
from direct.gui import DirectGuiGlobals as DGG
from ui.components import fade_in
from compare.colors import algo_rgb
from direct.interval.IntervalGlobal import Sequence, LerpPosInterval

# ---- everything added on top of the original game lives in the fire2 folder
from fire2 import state
from fire2.state import grid, cost, terrain
from fire2.settings import *          # sizes, LEVELS, THEME, colors
from fire2.terrain import make_terrain
from fire2.levels import LevelsMixin
from fire2.scenery import SceneryMixin
from fire2.path_fx import PathFxMixin
from fire2.search_fx import SearchFxMixin     # feature E: glow, bright head, mud texture
from ui.hud import HudMixin                  # feature E/F: mini map + speed slider
from ui.menus import MenuMixin                # feature F: main menu, custom maze, settings
from ui.layout import LayoutMixin             # Part 5: main visualization screen layout
from ui.controls import ControlsMixin         # Part 6: Run / Pause / Step / Reset / Camera
from fire2 import ambush
from fire2.ambush import AmbushMixin
# ---- feature I (member 3): comparison dashboard + race mode live in compare/
from compare.dashboard import DashboardMixin
from compare.race import RaceMixin
from compare.colors import STRUCTURE
# ---- new: 3D girl, victory effect, winner banner + optimality (extras/)
from extras.girl import build_girl
from extras.victory import VictoryMixin
from extras.winner import WinnerMixin, optimality, pick_winner, fmt_pct

HERE = Path(__file__).resolve().parent


# ------------------------------------------------------------ maze
def make_maze():
    if state.custom:                         # maze painted in the Custom Maze editor (ui/menus.py)
        cg, cc, ct = state.custom
        set_endpoints(*state.custom_ends)    # Part 7: the editor can move the start and the exit
        grid[:] = [r[:] for r in cg]
        cost[:] = [r[:] for r in cc]
        terrain[:] = [r[:] for r in ct]
        state.fire_cells, state.fire_on, state.fire_orig = [], set(), {}
        state.fire_t0.clear(); state.fire_spent.clear()
        return
    set_endpoints(DEFAULT_START, DEFAULT_GOAL)   # a normal level: start / exit in the corners
    cfg = LEVELS[state.level]
    g = [[1] * W for _ in range(H)]

    def carve(x, y):
        g[y][x] = 0
        dirs = [(2, 0), (-2, 0), (0, 2), (0, -2)]
        random.shuffle(dirs)
        for dx, dy in dirs:
            nx, ny = x + dx, y + dy
            if 0 < nx < W - 1 and 0 < ny < H - 1 and g[ny][nx] == 1:
                g[y + dy // 2][x + dx // 2] = 0
                carve(nx, ny)

    carve(1, 1)
    cand = []
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            if g[y][x] == 1 and (
                (g[y][x - 1] == 0 and g[y][x + 1] == 0)
                or (g[y - 1][x] == 0 and g[y + 1][x] == 0)
            ):
                cand.append((x, y))
    random.shuffle(cand)
    for x, y in cand[:cfg["extra_openings"]]:
        g[y][x] = 0

    # terrain types (grass / mud / water) - see fire2/terrain.py
    c, t = make_terrain(g, cfg)
    grid[:], cost[:], terrain[:] = g, c, t
    # level 3: choose the hidden fire places ONCE for this maze (fire2/ambush.py)
    state.fire_cells, state.fire_on, state.fire_orig = [], set(), {}
    state.fire_t0.clear(); state.fire_spent.clear()
    if cfg.get("ambush"):
        ambush.choose(plan_from, ALGOS)
        if not state.fire_cells:             # a maze with only one possible road can't hold fire
            return make_maze()               # (the goal would be cut off): make another maze


# ------------------------------------------------------------ search
def neighbors(p):
    x, y = p
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nx, ny = x + dx, y + dy
        if 0 <= nx < W and 0 <= ny < H and grid[ny][nx] == 0 and cost[ny][nx] is not None:
            yield (nx, ny)


def build_path(parent):
    path, n = [], GOAL
    while n is not None:
        path.append(n)
        n = parent[n]
    return path[::-1]


def path_cost(path):
    return sum(cost[y][x] for x, y in path[1:])


def h(p):
    return abs(p[0] - GOAL[0]) + abs(p[1] - GOAL[1])


def bfs():
    q = deque([START])
    parent = {START: None}
    order = []
    while q:
        n = q.popleft()
        order.append(n)
        if n == GOAL:
            break
        for m in neighbors(n):
            if m not in parent:
                parent[m] = n
                q.append(m)
    return build_path(parent), order


def dfs():
    stack = [(START, None)]
    parent, seen, order = {}, set(), []
    while stack:
        n, p = stack.pop()
        if n in seen:
            continue
        seen.add(n)
        parent[n] = p
        order.append(n)
        if n == GOAL:
            break
        for m in neighbors(n):
            if m not in seen:
                stack.append((m, n))
    return build_path(parent), order


def best_first(kind):
    cnt = 0
    pq = [(0, 0, START)]
    parent = {START: None}
    g = {START: 0}
    closed, order = set(), []
    while pq:
        _, _, n = heapq.heappop(pq)
        if n in closed:
            continue
        closed.add(n)
        order.append(n)
        if n == GOAL:
            break
        for m in neighbors(n):
            ng = g[n] + cost[m[1]][m[0]]
            if kind == "greedy":
                if m not in parent:
                    parent[m] = n
                    g[m] = ng
                    cnt += 1
                    heapq.heappush(pq, (h(m), cnt, m))
            elif m not in g or ng < g[m]:
                g[m] = ng
                parent[m] = n
                cnt += 1
                pr = ng if kind == "ucs" else ng + h(m)
                heapq.heappush(pq, (pr, cnt, m))
    return build_path(parent), order


ALGOS = {
    "BFS": bfs,
    "DFS": dfs,
    "UCS": lambda: best_first("ucs"),
    "Greedy": lambda: best_first("greedy"),
    "A*": lambda: best_first("astar"),
}
def plan_from(name, start):
    """Run algorithm `name` from `start` (the start cell, or the cell the agent stands on)."""
    global START
    old = START
    START = start
    try:
        return ALGOS[name]()
    finally:
        START = old


KEYS = {"1": "BFS", "2": "DFS", "3": "UCS", "4": "Greedy", "5": "A*"}


# ------------------------------------------------------------ sounds
def make_wav(name, notes, vol=0.4):
    path = HERE / name
    if path.exists():
        return
    rate, frames = 22050, bytearray()
    for freq, dur in notes:
        n = int(rate * dur)
        for i in range(n):
            v = int(32767 * vol * (1 - i / n) * math.sin(2 * math.pi * freq * i / rate))
            frames += struct.pack("<h", v)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(bytes(frames))


# ------------------------------------------------------------ geometry
def make_cube_node():
    """Unit cube centered at the origin (with normals so lighting works)."""
    vdata = GeomVertexData("cube", GeomVertexFormat.getV3n3t2(), Geom.UHStatic)
    vw = GeomVertexWriter(vdata, "vertex")
    nw = GeomVertexWriter(vdata, "normal")
    tw = GeomVertexWriter(vdata, "texcoord")
    tris = GeomTriangles(Geom.UHStatic)
    faces = [
        ((1, 0, 0), [(.5, -.5, -.5), (.5, .5, -.5), (.5, .5, .5), (.5, -.5, .5)]),
        ((-1, 0, 0), [(-.5, .5, -.5), (-.5, -.5, -.5), (-.5, -.5, .5), (-.5, .5, .5)]),
        ((0, 1, 0), [(.5, .5, -.5), (-.5, .5, -.5), (-.5, .5, .5), (.5, .5, .5)]),
        ((0, -1, 0), [(-.5, -.5, -.5), (.5, -.5, -.5), (.5, -.5, .5), (-.5, -.5, .5)]),
        ((0, 0, 1), [(-.5, -.5, .5), (.5, -.5, .5), (.5, .5, .5), (-.5, .5, .5)]),
        ((0, 0, -1), [(-.5, .5, -.5), (.5, .5, -.5), (.5, -.5, -.5), (-.5, -.5, -.5)]),
    ]
    idx = 0
    for n, corners in faces:
        for c, uv in zip(corners, ((0, 0), (1, 0), (1, 1), (0, 1))):
            vw.addData3(*c)
            nw.addData3(*n)
            tw.addData2(*uv)
        tris.addVertices(idx, idx + 1, idx + 2)
        tris.addVertices(idx, idx + 2, idx + 3)
        idx += 4
    geom = Geom(vdata)
    geom.addPrimitive(tris)
    node = GeomNode("cube")
    node.addGeom(geom)
    return NodePath(node)


# ------------------------------------------------------------ app
class MazeApp(ControlsMixin, LayoutMixin, HudMixin, MenuMixin, SearchFxMixin, LevelsMixin, SceneryMixin, PathFxMixin,
              AmbushMixin,
              DashboardMixin, RaceMixin, VictoryMixin, WinnerMixin,
              ShowBase):   # compare/: dashboard + race | extras/: victory + winner
    def __init__(self):
        ShowBase.__init__(self)
        self.disableMouse()
        self.setup_background()
        self.render.setAntialias(AntialiasAttrib.MAuto)
        self.render.setShaderAuto()

        self.cube = make_cube_node()
        try:
            self.sphere = self.loader.loadModel("models/misc/sphere")
            self.sphere_scale = 0.5          # this model has radius 1 -> diameter 2
        except Exception:
            self.sphere = self.cube
            self.sphere_scale = 1.0

        # lights (Z is up in Panda3D)
        amb = AmbientLight("amb")
        amb.setColor((0.55, 0.55, 0.6, 1))
        self.render.setLight(self.render.attachNewNode(amb))
        sun = DirectionalLight("sun")
        sun.setColor((0.85, 0.85, 0.8, 1))
        sun_np = self.render.attachNewNode(sun)
        sun_np.setHpr(-30, -55, 0)
        self.render.setLight(sun_np)

        # sounds
        self.snd = {}
        try:
            make_wav("step.wav", [(150, 0.07)], 0.5)
            make_wav("mud.wav", [(80, 0.12)], 0.6)
            make_wav("win.wav", [(523, 0.15), (659, 0.15), (784, 0.15), (1047, 0.35)])
            for k in ("step", "mud", "win"):
                self.snd[k] = self.loader.loadSfx(Filename.fromOsSpecific(str(HERE / f"{k}.wav")))
        except Exception as e:
            print("sound disabled:", e)

        self.S = dict(phase="idle", mode="heli", name="", path=[], order=[],
                      i=0, pi=0, idx=1, res=None, sound=True)
        self.results = {}
        self.tiles, self.markers, self.rows = [], [], []
        self.pulses = []
        self.fx_fresh, self.fx_heads = [], {}   # fire2/search_fx.py: glowing tiles + bright head
        self.race = None                     # compare/: active race, None when not racing
        self.plan_from = plan_from           # compare/: race plans with Amira's algorithms
        self.make_maze_fn = make_maze        # compare/: race copies this maze for each algorithm
        self.world = None
        self.labels = None
        self.run_root = self.render.attachNewNode("run")
        self.cur_t = 0.0
        self.keys = {k: False for k in
                     ("arrow_up", "arrow_down", "arrow_left", "arrow_right", "e", "q", "mouse3")}
        self.last_mouse = None

        self.make_floor()
        self.make_hero()
        self.make_goal()
        self.make_ui()
        self.build_dashboard()               # compare/: the hidden dashboard panel
        self.build_victory()                 # extras/: confetti, banner, victory sound
        self.build_winner()                  # extras/: winner banner + optimality
        self.build_layout()                  # Part 5: header, panels, viewport, status bar
        self.build_controls()                # Part 6: control buttons in the bottom bar
        self.apply_prefs()                   # Part 10: the saved settings become the live ones

        for k in KEYS:
            self.accept(k, self.on_number, [k])
        self.accept("a", self.in_game, [self.start_race])   # compare/: A = race all five
        self.accept("d", self.toggle_dashboard)                 # compare/: D = dashboard
        self.accept("w", self.toggle_winner)                    # extras/: W = winner banner
        self.accept("r", self.in_game, [self.replay])
        self.accept("n", self.in_game, [self.ctl_new_maze])
        self.accept("l", self.show_menu)
        self.accept("h", self.set_mode, ["heli"])
        self.accept("t", self.set_mode, ["third"])
        self.accept("f", self.set_mode, ["free"])
        self.accept("m", self.toggle_sound)
        self.accept("i", self.toggle_minimap)                   # ui/hud.py: I = mini map
        self.accept("escape", self.on_escape)      # ui/menus.py: back one screen / quit
        for k in self.keys:
            self.accept(k, self.set_key, [k, True])
            self.accept(k + "-up", self.set_key, [k, False])

        make_maze()
        self.build_world()
        self.set_mode("heli")
        self.status.setText("")
        self.show_screen("main")             # ui/menus.py: the main menu opens first
        self.taskMgr.add(self.update, "update")

    def box(self, parent, pos, scale, col):
        n = self.cube.copyTo(parent)
        n.setPos(*pos)
        n.setScale(*scale)
        n.setColor(col)
        return n

    def ball(self, parent, pos, diameter, col):
        n = self.sphere.copyTo(parent)
        n.setPos(*pos)
        n.setScale(diameter * self.sphere_scale)
        n.setColor(col)
        return n

    def play(self, name):
        if self.S["sound"] and name in self.snd:
            try:
                self.snd[name].play()
            except Exception:
                pass

    def set_key(self, k, v):
        self.keys[k] = v
        if k == "mouse3" and not v:
            self.last_mouse = None

    def on_number(self, k):
        if self.S["phase"] == "menu":
            if self.menu_screen == "levels":
                self.choose_level(int(k))
        else:
            self.start_algo(KEYS[k])

    def make_hero(self):
        self.hero = self.render.attachNewNode("hero")
        self.hero.setPos(START[0], START[1], 0)
        g = build_girl(self, self.hero)      # extras/girl.py: the cute 3D girl
        self.vis, self.legs, self.arms = g["vis"], g["legs"], g["arms"]

    def animate_walk(self, dt, speed):
        self.cur_t += dt * speed * 7
        a = math.sin(self.cur_t) * 35
        for i in range(2):
            sgn = 1 if i == 0 else -1
            self.legs[i].setP(a * sgn)
            self.arms[i].setP(-a * sgn)
        self.vis.setZ(abs(math.sin(self.cur_t)) * 0.05)

    def reset_pose(self):
        for p in self.legs + self.arms:
            p.setP(0)
        self.vis.setZ(0)

    def make_goal(self):
        self.goal = self.render.attachNewNode("goal")
        self.goal.setPos(GOAL[0], GOAL[1], 0)
        self.box(self.goal, (0, 0, 0.2), (0.5, 0.35, 0.3), C(150, 95, 40))
        self.box(self.goal, (0, 0, 0.4), (0.52, 0.37, 0.12), COL_GOLD)
        self.ball(self.goal, (0, 0.19, 0.3), 0.1, COL_GOLD)

    def make_ui(self):
        self.status = OnscreenText(text="", parent=self.a2dTopCenter, pos=(0, -0.09),
                                   scale=0.065, fg=T_YELLOW, shadow=(0, 0, 0, 1),
                                   bg=(0, 0, 0, 0.45))
        self.hint = OnscreenText(           # ui/layout.py: moves into the bottom status bar
            text="H Helicopter | T Third Person | F Free Roam | M Sound | I Mini map\n"
                 "1-5 Algorithms | A Race all | D Dashboard | W Winner | R Replay | N New maze | L Levels | Esc Menu",
            parent=self.a2dBottomCenter, pos=(0, 0.1), scale=0.045,
            fg=T_GRAY, shadow=(0, 0, 0, 1), bg=(0, 0, 0, 0.45))
        self.panel = DirectFrame(parent=self.a2dTopLeft, frameColor=(0, 0, 0, 0.65),
                                 frameSize=(0, 1, -1, 0), pos=(0.03, 0, -0.12))
        self.panel.hide()
        self.build_menu()                    # legend + level menu (fire2/levels.py)

    def toggle_results(self):
        """O key / the Hide Results button: show or hide the Search Results card."""
        if self.S["phase"] == "menu":
            return
        if not self.results:
            self.status.setText("No results yet - run an algorithm first (1-5 then Run).")
            return
        self.results_hidden = not getattr(self, "results_hidden", False)
        self.show_table()
        self._ctl_sig = None

    def show_table(self):
        """The Search Results card (top-left of the maze area): one row per algorithm that
        has run, ranked by cost. It can be hidden (x on the card, O key or the bar button)."""
        for r in self.rows:
            r.destroy()
        self.rows.clear()
        hidden = getattr(self, "results_hidden", False)
        if not self.results or hidden:
            self.panel.hide()
            return
        ranked = sorted(self.results.items(), key=lambda kv: (kv[1][0], kv[1][2]))
        opt = optimality(self.results)          # extras/winner.py: best cost / cost * 100
        multi = len(self.results) > 1           # one result alone says nothing about optimality
        winner = pick_winner(self.results)
        add = self.rows.append
        pad, rh, sc = 0.045, 0.064, 0.033
        w = 1.50
        top = 0.135                                   # header + column titles
        h = top + rh * len(ranked) + 0.04
        self.panel["frameColor"] = (0.075, 0.09, 0.14, 0.93)
        self.panel["frameSize"] = (0, w, -h, 0)
        self.panel.setPos(0, 0, 0)
        P = self.table_root

        def box_(x0, x1, z0, z1, col):
            add(DirectFrame(parent=P, frameColor=col, frameSize=(x0, x1, z0, z1)))

        def txt(t, x, z, col, align=TextNode.ALeft, scale=sc):
            add(OnscreenText(text=str(t), parent=P, align=align, pos=(x, z), scale=scale,
                             fg=col, mayChange=False))

        box_(-0.004, w + 0.004, -h - 0.004, 0.004, (0.23, 0.26, 0.36, 1))      # border
        box_(0, w, -h, 0, (0.075, 0.09, 0.14, 0.95))
        box_(0, w, -0.006, 0, (0.35, 0.55, 0.94, 1))                          # accent line
        txt("SEARCH RESULTS", pad, -0.062, (0.92, 0.94, 0.98, 1), scale=0.042)
        txt(f"{len(ranked)} algorithm" + ("s" if len(ranked) > 1 else ""),
            pad + 0.50, -0.062, (0.57, 0.6, 0.68, 1), scale=0.027)
        close = DirectButton(parent=P, text="x", text_fg=(0.8, 0.84, 0.92, 1), text_scale=0.045,
                             text_pos=(0, -0.016), frameSize=(-0.032, 0.032, -0.032, 0.032),
                             pos=(w - 0.05, 0, -0.047), relief=DGG.FLAT, command=self.toggle_results,
                             frameColor=((0.14, 0.16, 0.24, 1), (0.55, 0.22, 0.22, 1),
                                         (0.4, 0.15, 0.15, 1), (0.1, 0.1, 0.1, 1)),
                             rolloverSound=None, clickSound=None, pressEffect=0)
        add(close)
        cols = dict(cost=0.43, steps=0.54, nodes=0.67, ms=0.79, opt=1.04, ds=1.10)
        zh = -0.118
        muted = (0.57, 0.6, 0.68, 1)
        txt("ALGORITHM", pad + 0.045, zh, muted, scale=0.026)
        for k, t in (("cost", "COST"), ("steps", "STEPS"), ("nodes", "NODES"), ("ms", "MS"),
                     ("opt", "OPTIMALITY")):
            txt(t, cols[k], zh, muted, TextNode.ARight, 0.026)
        txt("DATA STRUCTURE", cols["ds"], zh, muted, scale=0.026)
        box_(pad, w - pad, zh - 0.017, zh - 0.0145, (0.23, 0.26, 0.36, 1))
        for r, (name, (c, s_, n, ms)) in enumerate(ranked):
            zc = -(top + rh * r + rh / 2) + 0.004          # text baseline centre of the row
            z0, z1 = -(top + rh * (r + 1)), -(top + rh * r)
            win = multi and name == winner
            if win:
                box_(0.012, w - 0.012, z0 + 0.004, z1 - 0.004, (0.12, 0.32, 0.2, 0.9))
                box_(0.012, 0.02, z0 + 0.004, z1 - 0.004, (0.45, 0.9, 0.5, 1))
            elif r % 2 == 1:
                box_(0.012, w - 0.012, z0 + 0.004, z1 - 0.004, (0.11, 0.13, 0.2, 0.8))
            col = algo_rgb(name)
            box_(pad, pad + 0.022, zc - 0.007, zc + 0.017, col)               # colour chip
            txt(name, pad + 0.045, zc - 0.012, (0.94, 0.95, 0.98, 1))
            val = (0.88, 0.9, 0.95, 1)
            txt(c, cols["cost"], zc - 0.012, val, TextNode.ARight)
            txt(s_, cols["steps"], zc - 0.012, val, TextNode.ARight)
            txt(n, cols["nodes"], zc - 0.012, val, TextNode.ARight)
            txt(f"{ms:.2f}", cols["ms"], zc - 0.012, val, TextNode.ARight)
            o = opt[name]
            if not multi:
                otxt, ocol = "-", val
            elif win:
                otxt, ocol = fmt_pct(o) + "  best", (0.55, 0.95, 0.6, 1)
            elif o >= 99.995:
                otxt, ocol = fmt_pct(o), (0.55, 0.95, 0.6, 1)
            else:
                otxt, ocol = fmt_pct(o), (0.96, 0.45, 0.42, 1)
            txt(otxt, cols["opt"], zc - 0.012, ocol, TextNode.ARight)
            txt(STRUCTURE[name], cols["ds"], zc - 0.012, (0.68, 0.72, 0.8, 1), scale=0.03)
        if getattr(self, "dash_visible", False):
            self.panel.hide()                   # Part 8: the dashboard shows the same table
            self.table_root.hide()
        else:
            self.panel.show()
            self.table_root.show()
            fade_in(self.table_root)

    def clear_run(self):
        self.hide_victory()                  # extras/: confetti, banner, zoom stop
        self.hide_winner()                   # extras/: winner banner closes
        self.end_race()                      # compare/: a new single run ends the race
        self.hide_dashboard()                # compare/: stale charts close on a new run
        self.run_root.removeNode()
        self.run_root = self.render.attachNewNode("run")
        self.clear_fx()                      # fire2/search_fx.py: glow list + bright head
        self.tiles.clear()
        self.markers.clear()
        self.pulses.clear()

    def reset_hero(self):
        self.hero.setPos(START[0], START[1], 0)
        self.hero.setH(0)
        self.reset_pose()

    def new_maze(self):
        make_maze()
        self.build_world()
        self.results.clear()
        self.clear_run()
        self.S["phase"] = "idle"
        self.reset_hero()
        self.goal.setPos(GOAL[0], GOAL[1], 0)    # Part 7: exit may have moved (custom maze)
        self.place_minimap_goal()
        self.show_table()
        what = "Custom maze" if state.custom else f"{LEVELS[state.level]['name']} level"
        self.status.setText(f"{what} - press 1 to 5 | A all | Esc menu")

    def start_algo(self, name):
        self.clear_run()
        self.reset_fire()                    # every run starts with NO fire (fire2/ambush.py)
        self.ctl_paused = self.ctl_step = False
        ok, why = self.check_maze()          # Part 6: never run on a missing / unsolvable maze
        if not ok:
            self.S.update(phase="idle", name="", path=[], order=[], i=0, pi=0, idx=1, res=None)
            self.reset_hero()
            self.status.setText(why)
            return
        self.sel_algo = self.last_algo = name
        t0 = pytime.perf_counter()
        path, order = ALGOS[name]()
        ms = (pytime.perf_counter() - t0) * 1000
        self.S.update(name=name, path=path, order=order, i=0, idx=1, phase="search",
                      res=(path_cost(path), len(path) - 1, len(order), ms),
                      walked=[START], nodes=len(order), ms=ms, replans=0)
        self.reset_hero()
        self.status.setText(f"Running {name}...")

    def replay(self):                        # R key and the Replay button
        self.ctl_replay()

    def run_all(self):
        self.clear_run()
        self.S["phase"] = "idle"
        self.reset_hero()
        self.reset_fire()
        for name, fn in ALGOS.items():
            t0 = pytime.perf_counter()
            if state.fire_cells:             # level 3: whole run incl. meeting fire and replanning
                c_, s_, n_, _ = ambush.simulate(plan_from, name)
                self.results[name] = (c_, s_, n_, (pytime.perf_counter() - t0) * 1000)
                continue
            p, o = fn()
            self.results[name] = (path_cost(p), len(p) - 1, len(o), (pytime.perf_counter() - t0) * 1000)
        self.show_table()
        best = min(self.results, key=lambda k: (self.results[k][0], self.results[k][2]))
        self.status.setText(f"Lowest cost: {best}")

    def set_mode(self, m):
        self.S["mode"] = m
        self._cam_fov = 40 if m == "heli" else 75    # Part 7 fix: the fit widens it when it must
        self.camLens.setFov(self._cam_fov)
        if m == "heli":
            cx, cy = (W - 1) / 2, (H - 1) / 2
            if HELI_TILT > 0:
                self.camera.setPos(cx, cy - HELI_TILT * CAM_H, CAM_H * 0.92)
                self.camera.lookAt(Point3(cx, cy, 0))
            else:
                self.camera.setPos(cx, cy, CAM_H)
                self.camera.setHpr(0, -90, 0)
        elif m == "free":
            self.camera.setPos((W - 1) / 2, -4, 14)
            self.camera.lookAt(Point3((W - 1) / 2, (H - 1) / 2, 0))
            self.fit_free_camera()                   # whole maze visible when free roam starts
        self._fit_lens()                             # Part 7 fix: keep the maze inside its area

    def update(self, task):
        dt = globalClock.getDt()
        S = self.S
        self.goal.setH(self.goal.getH() + 90 * dt)
        ph = S["phase"]
        stepping = False                     # Part 6: Pause freezes the run, Step lets one unit through
        if self.ctl_paused and ph in ("search", "mark", "walk", "fire"):
            if self.ctl_step:
                self.ctl_step, stepping = False, True
            else:
                ph = "paused"                # no branch below matches: the run stands still
        elif self.ctl_paused or self.ctl_step:
            self.ctl_paused = self.ctl_step = False

        self.update_pulses()                 # pulsing lights (fire2/path_fx.py)
        self.update_hud()                    # ui/hud.py: mini map follows the hero
        self.update_layout()                 # ui/layout.py: panels follow the run
        self.update_controls()               # ui/controls.py: buttons follow the run
        self.update_search_fx()              # glowing explored cells + bright head (search_fx.py)
        self.update_victory(dt)              # extras/: confetti + goal zoom

        if ph in ("race", "race_done"):      # compare/: the race runs and frames itself
            self.update_race(dt)
            return task.cont

        if ph == "search":
            order = S["order"]
            for _ in range(1 if stepping else max(1, int(state.reveal * dt))):
                if S["i"] < len(order):
                    x, y = order[S["i"]]
                    S["i"] += 1
                    self.tiles.append(self.explore_tile(self.run_root, x, y, COL_EXPLORED))
                    self.set_head("single", self.run_root, x, y)     # the cell checked right now
            if S["i"] >= len(order):
                self.clear_head("single")
                S["pi"] = 0
                S["phase"] = "mark"
                self.status.setText(f"{S['name']}: final path found!")

        elif ph == "mark":
            path = S["path"]
            for _ in range(1 if stepping else max(1, int(PATH_REVEAL_RATE * state.pace() * dt))):
                if S["pi"] < len(path):
                    self.add_path_piece(path, S["pi"])
                    S["pi"] += 1
            if S["pi"] >= len(path):
                self.results[S["name"]] = S["res"]
                self.results_source = "single"      # Part 8: what the dashboard compares
                self.show_table()
                if len(self.results) == len(ALGOS):          # extras/: all five known -> winner
                    self.show_winner()
                S["phase"] = "walk"
                self.status.setText(f"{S['name']}: walking | cost = {S['res'][0]}")

        elif ph == "fire":                   # standing still, fire blocks the way: replan from here
            S["t"] += dt
            if S["t"] >= 1.0 or stepping:
                self.fire_replan(plan_from, path_cost)

        elif ph == "walk":
            path = S["path"]
            if S["idx"] < len(path):
                tx, ty = path[S["idx"]]
                p = self.hero.getPos()
                d = Vec3(tx - p.x, ty - p.y, 0)
                dist = d.length()
                speed = BASE_SPEED / cost[ty][tx] * state.pace()      # slider: slow / fast character
                if dist > 1e-3:
                    yaw = math.degrees(math.atan2(-d.x, d.y))
                    diff = (yaw - self.hero.getH() + 180) % 360 - 180
                    self.hero.setH(self.hero.getH() + diff * min(1, 14 * dt))
                step = 1e9 if stepping else speed * dt        # Step = walk exactly one cell
                if dist <= step:
                    self.hero.setPos(tx, ty, 0)
                    S["idx"] += 1
                    S["walked"].append((tx, ty))
                    self.play("mud" if cost[ty][tx] > 1 else "step")
                    if state.fire_cells and self.fire_check(S):     # fire lit up ahead: stop
                        self.reset_pose()
                        return task.cont
                else:
                    d.normalize()
                    self.hero.setPos(p.x + d.x * step, p.y + d.y * step, 0)
                self.animate_walk(dt, speed / BASE_SPEED + 0.4)
            else:
                S["phase"] = "done"
                self.reset_pose()
                self.celebrate(S["name"], S["res"][0], S["res"][1])   # extras/victory.py
                self.status.setText(f"{S['name']} reached the exit! | cost = {S['res'][0]}")

        # camera
        cam = self.camera
        if S["mode"] == "third":
            fwd = self.render.getRelativeVector(self.hero, Vec3(0, 1, 0))
            target = self.hero.getPos() - fwd * 2.3 + Vec3(0, 0, 2.4)
            cur = cam.getPos()
            k = min(1, 6 * dt)
            cam.setPos(cur + (target - cur) * k)
            cam.lookAt(self.hero.getPos() + Vec3(0, 0, 0.7))
        elif S["mode"] == "free":
            sp = 9 * dt
            q = cam.getQuat(self.render)
            fwd, right = q.getForward(), q.getRight()
            kf = self.keys["arrow_up"] - self.keys["arrow_down"]
            kr = self.keys["arrow_right"] - self.keys["arrow_left"]
            ku = self.keys["e"] - self.keys["q"]
            cam.setPos(cam.getPos() + fwd * (kf * sp) + right * (kr * sp) + Vec3(0, 0, ku * sp))
            if self.keys["mouse3"] and self.mouseWatcherNode.hasMouse():
                mx, my = self.mouseWatcherNode.getMouseX(), self.mouseWatcherNode.getMouseY()
                if self.last_mouse is not None:
                    dx, dy = mx - self.last_mouse[0], my - self.last_mouse[1]
                    cam.setH(cam.getH() - dx * 90)
                    cam.setP(max(-89, min(89, cam.getP() + dy * 90)))
                self.last_mouse = (mx, my)
            else:
                self.last_mouse = None
        return task.cont


if __name__ == "__main__":
    MazeApp().run()
