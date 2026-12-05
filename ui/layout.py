"""
Part 5 - MAIN VISUALIZATION SCREEN LAYOUT.

The 3D maze stays the centre of the screen. This module builds the 2D frame
around it, only from the Part 3/4 building blocks (ui/theme.py tokens,
ui/components.py widgets), in seven areas with their own place:

    1. header        top bar: title, navigation buttons, tagline
    2. left panel    algorithm list, difficulty list and the search legend
    3. viewport      the 3D maze itself: thin border lines only, nothing over it
    4. right panel   search information: algorithm, difficulty, start, goal,
                     status, explored nodes, path cost, path steps, camera view
    5. mini map      bottom of the right panel (the map from ui/hud.py)
    6. legend        inside the left panel, one short line per entry
    7. bottom bar    status message + key hints

Layout only. Nothing here runs an algorithm, plans a path or changes a maze
cell: every value on screen is read from the game state (self.S, self.results,
fire2.state), so the panels follow a run by themselves. Run controls stay on
the keys the game already has (1-5, A, D, R, N, L).

Sizes are in aspect2d units, where 2.0 = the window height, so a panel keeps
its height when the window is resized. The left and right panels are re-anchored
to the window edges whenever the aspect ratio changes, and the centre viewport
is whatever is left between them.

The 3D scene is drawn behind this 2D frame, so the lens is fitted to the free
area: _fit_lens() widens the helicopter view just enough that the whole maze
stays between the header, the bottom bar and the two side panels instead of
running under them.
"""
import math

from direct.gui import DirectGuiGlobals as DGG
from direct.gui.DirectGui import DirectButton, DirectFrame
from panda3d.core import Point3, TextNode, Vec4

from compare.colors import ALGO_ORDER, algo_rgb
from fire2 import state
from fire2.settings import (GOAL, H, LEVELS, START, T_FIRE, T_GLOW, T_LIME, T_MUD,
                            T_ROAD, T_SKY, T_WATER, T_YELLOW, W, WALL_H)
from ui.components import Slider, button, label, panel
from ui.theme import COL, FONT

# ---------------------------------------------------------------- metrics
# (aspect2d units: the window is 2.0 high, so these scale with the window height)
HEADER_H = 0.16          # top navigation bar
BAR_H = 0.24             # bottom bar: control buttons, status message, key hints (Part 6)
GAP = 0.02               # distance between two areas
PAD = 0.04               # padding inside a panel
LEFT_W = 0.50            # left control panel
RIGHT_W = 0.54           # right information panel
PANEL_TOP = 1 - HEADER_H - GAP          # 0.82
PANEL_BOTTOM = -1 + BAR_H + GAP         # -0.74
PANEL_H = PANEL_TOP - PANEL_BOTTOM      # 1.56

VP_COL = Vec4(0.30, 0.34, 0.46, 0.55)   # the thin lines around the 3D view
BORDER_W = 0.004         # thickness of a panel border
HL = Vec4(0.35, 0.55, 0.94, 0.40)   # the bar behind the selected row
HEAD_SCALE = 0.055       # panel heading size (fits inside a 0.5 wide panel)
ROW = 0.075              # distance between two rows in a list

# short data-structure names: the full ones live in the results table
SHORT_STRUCTURE = {"BFS": "Queue", "DFS": "Stack", "UCS": "PQ g",
                   "Greedy": "PQ h", "A*": "PQ g+h"}
DIFF_TAG = {1: "simple maze", 2: "terrain", 3: "terrain + fire"}

# what the search is doing, in words, and the colour it gets
PHASE_TEXT = {
    "idle": ("Ready", COL.TEXT_MUTED),
    "search": ("Searching", COL.ACCENT_PRIMARY),
    "mark": ("Path found", COL.SUCCESS),
    "walk": ("Walking to the exit", COL.SUCCESS),
    "done": ("Reached the exit", COL.SUCCESS),
    "fire": ("Fire: replanning", COL.WARNING),
    "race": ("Race: five mazes", COL.ACCENT_SECONDARY),
    "race_done": ("Race finished", COL.SUCCESS),
    "menu": ("Menu", COL.TEXT_MUTED),
    "paused": ("Paused", COL.WARNING),
}

LV_COL = {1: (0.47, 0.86, 0.47, 1), 2: (0.98, 0.75, 0.27, 1), 3: (0.92, 0.37, 0.37, 1)}
VIEW_NAME = {"heli": "Helicopter", "third": "Third person", "free": "Free roam"}

HINTS = ("Space run/pause  |  S step  |  X reset  |  R replay  |  1-5 run algorithm  |  A race  |  "
         "D dashboard  |  O results  |  W winner  |  N new maze  |  L levels  |  H/T/F camera  |  I map  |  M sound  |  Esc menu")


class LayoutMixin:
    # ------------------------------------------------------------ build once
    def build_layout(self):
        """Create every area once; _apply_layout() places them for the window size."""
        self.lay_visible = False
        self._lay_aspect = None
        self._lay_sig = None
        self._lay_legend_items = []
        self.lay_root = self.aspect2d.attachNewNode("layout")
        self._build_header()
        self._build_viewport()
        self._build_left_panel()
        self._build_right_panel()
        self._build_bottom_bar()
        self._build_race_strip()
        self._lay_take_over()
        self._apply_layout(self.getAspectRatio())
        self._refresh_legend()
        self.lay_root.hide()

    @staticmethod
    def _card(parent, width, height):
        """A panel with its border: the border is a child, so the two always move
        together (ui.components.panel draws it as a sibling instead)."""
        f = panel(parent, (0, width, -height, 0), color=COL.PANEL, bordered=False)
        DirectFrame(parent=f, frameColor=COL.BORDER,
                    frameSize=(-BORDER_W, width + BORDER_W, -height - BORDER_W, BORDER_W))
        return f

    @staticmethod
    def _sep(parent, width, y):
        """A one-pixel divider line across a panel, y = distance from its top edge."""
        return panel(parent, (PAD, width - PAD, y - 0.0015, y + 0.0015),
                     color=COL.BORDER, bordered=False)

    # ------------------------------------------------------------ 1. header
    def _build_header(self):
        self.hdr = panel(self.lay_root, (-1, 1, -HEADER_H, 0), color=COL.BG_SECONDARY,
                         bordered=False)
        self.hdr.setPos(0, 0, 1)
        self.hdr_line = panel(self.lay_root, (-1, 1, -HEADER_H - 0.004, -HEADER_H),
                              color=COL.ACCENT_PRIMARY, bordered=False)
        self.hdr_line.setPos(0, 0, 1)
        self.hdr_title = label(self.hdr, "MAZE SEARCH 3D", (-1 + 0.06, -HEADER_H / 2),
                               kind="heading", align=TextNode.ALeft)
        self.hdr_tag = label(self.hdr, "Search Algorithms Visualization",
                             (1 - 0.06, -HEADER_H / 2), kind="small", align=TextNode.ARight)
        nav = [("Menu", "main"), ("Levels", "levels"), ("How to Play", "howto"),
               ("Settings", "settings")]
        bw, gap = 0.34, 0.02
        x = -(len(nav) * bw + (len(nav) - 1) * gap) / 2 + bw / 2
        tips = {"main": "Back to the main menu (Esc)",
                "levels": "Choose a level and start a new maze",
                "howto": "How to play: algorithms, data structures, maze, controls",
                "settings": "Sound, search speed, start camera, mini map, key hints"}
        for text, dest in nav:
            button(self.hdr, text, (x, 0, -HEADER_H / 2), self.show_screen, kind="secondary",
                   width=bw, height=0.075, text_scale=FONT.SMALL, extra_args=[dest],
                   tip=tips.get(dest), tip_above=False)
            x += bw + gap

    # ------------------------------------------------------------ 3. viewport
    def _build_viewport(self):
        """The 3D maze area: four thin lines and one small caption, no panel over it."""
        mk = lambda: DirectFrame(parent=self.lay_root, frameColor=VP_COL,
                                 frameSize=(0, 1, 0, 0.003))
        self.vp_top, self.vp_bottom = mk(), mk()
        self.vp_left, self.vp_right = mk(), mk()
        self.vp_caption = label(self.lay_root, "", (0, 0, 0), kind="tiny")   # (caption removed: it only covered the maze)

    # ------------------------------------------------------------ 2./6. left panel
    def _build_left_panel(self):
        w = LEFT_W
        self.lay_left = self._card(self.lay_root, w, PANEL_H)
        label(self.lay_left, "CONTROL PANEL", (PAD, -0.075), kind="heading",
              align=TextNode.ALeft, scale=HEAD_SCALE)
        self._sep(self.lay_left, w, -0.105)

        # ---- algorithm list (the selected one is highlighted, nothing to click yet)
        label(self.lay_left, "ALGORITHM", (PAD, -0.15), kind="small", align=TextNode.ALeft)
        self.lay_algo = {}
        z = -0.195
        for name in ALGO_ORDER:
            hi = DirectFrame(parent=self.lay_left, frameColor=(0, 0, 0, 0),
                             frameSize=(0.02, w - 0.02, -0.03, 0.03), pos=(0, 0, z))
            DirectFrame(parent=hi, frameColor=algo_rgb(name),          # colour stripe = the
                        frameSize=(0, 0.012, -0.03, 0.03), pos=(0.02, 0, 0))   # algorithm's own colour
            nm = label(self.lay_left, name, (0.075, z - 0.0165), kind="body", align=TextNode.ALeft,
                       fg=algo_rgb(name))
            label(self.lay_left, SHORT_STRUCTURE[name], (w - PAD, z - 0.009), kind="tiny",
                  align=TextNode.ARight)
            DirectButton(parent=self.lay_left, relief=DGG.FLAT, pos=(0, 0, z),
                         frameSize=(0.02, w - 0.02, -0.03, 0.03),
                         frameColor=((0, 0, 0, 0), (0.35, 0.55, 0.94, 0.30),
                                     (0.35, 0.55, 0.94, 0.18), (0, 0, 0, 0)),
                         command=self.select_algo, extraArgs=[name],
                         rolloverSound=None, clickSound=None)       # Part 6: click = select
            self.lay_algo[name] = (hi, nm)
            z -= ROW

        # ---- difficulty list (the current level is highlighted)
        self._sep(self.lay_left, w, -0.56)
        label(self.lay_left, "DIFFICULTY", (PAD, -0.605), kind="small", align=TextNode.ALeft)
        self.lay_diff = {}
        z = -0.655
        for lv in (1, 2, 3):
            hi = DirectFrame(parent=self.lay_left, frameColor=(0, 0, 0, 0),
                             frameSize=(0.02, w - 0.02, -0.03, 0.03), pos=(0, 0, z))
            DirectFrame(parent=hi, frameColor=LV_COL[lv], frameSize=(0, 0.012, -0.03, 0.03),
                        pos=(0.02, 0, 0))
            nm = label(self.lay_left, f"{lv}   {LEVELS[lv]['name']}", (0.075, z - 0.0165),
                       kind="body", align=TextNode.ALeft, fg=LV_COL[lv])
            self.lay_diff[lv] = (hi, nm)
            z -= ROW

        # ---- legend (rebuilt by _refresh_legend when the level changes)
        self._sep(self.lay_left, w, -0.895)
        label(self.lay_left, "LEGEND", (PAD, -0.94), kind="small", align=TextNode.ALeft)
        self._lay_legend_y = -0.985

    # ------------------------------------------------------------ 4./5. right panel
    def _build_right_panel(self):
        w = RIGHT_W
        self.lay_right = self._card(self.lay_root, w, PANEL_H)
        label(self.lay_right, "SEARCH STATUS", (PAD, -0.075), kind="heading",
              align=TextNode.ALeft, scale=HEAD_SCALE)
        self._sep(self.lay_right, w, -0.105)

        self.lay_val = {}
        rows = [("algo", "Algorithm"), ("diff", "Difficulty"), ("start", "Start cell"),
                ("goal", "Goal cell"), ("status", "Status"), ("nodes", "Explored nodes"),
                ("cost", "Path cost"), ("steps", "Path steps"), ("view", "Camera")]
        z = -0.155
        for key, text in rows:
            label(self.lay_right, text, (PAD, z), kind="tiny", align=TextNode.ALeft)
            self.lay_val[key] = label(self.lay_right, "-", (w - PAD, z), kind="body",
                                      align=TextNode.ARight, scale=FONT.SMALL)
            z -= 0.058

        # ---- mini map area (the map itself is built in ui/hud.py and moved in here)
        self._sep(self.lay_right, w, -0.655)
        label(self.lay_right, "MINI MAP  (I)", (PAD, -0.70), kind="small", align=TextNode.ALeft)

    # ------------------------------------------------------------ race legend
    def _build_race_strip(self):
        """While the five racers run, their legend takes the top of the screen and
        the two side panels step aside, so every maze stays visible."""
        w, h = 1.78, 0.105
        f = panel(self.lay_root, (-w / 2, w / 2, -h / 2, h / 2), color=COL.BG_SECONDARY,
                  bordered=False)
        label(f, "RACE", (-w / 2 + 0.06, 0), kind="small", fg=COL.ACCENT_SECONDARY,
              align=TextNode.ALeft)
        x = -w / 2 + 0.30
        for name in ALGO_ORDER:
            label(f, name, (x, 0), kind="small", fg=algo_rgb(name), align=TextNode.ALeft)
            x += 0.235
        label(f, "same maze", (w / 2 - 0.06, 0), kind="tiny", align=TextNode.ARight)
        f.setPos(0, 0, PANEL_TOP - 0.06)
        f.hide()
        self.race_strip = f

    # ------------------------------------------------------------ 7. bottom bar
    def _build_bottom_bar(self):
        self.bar = panel(self.lay_root, (-1, 1, 0, BAR_H), color=COL.BG_SECONDARY,
                         bordered=False)
        self.bar.setPos(0, 0, -1)
        self.bar_line = panel(self.lay_root, (-1, 1, BAR_H, BAR_H + 0.004),
                              color=COL.ACCENT_PRIMARY, bordered=False)
        self.bar_line.setPos(0, 0, -1)

    # ------------------------------------------------------------ move existing HUD pieces in
    def _lay_take_over(self):
        """Bring the pieces the earlier parts already had into their new area:
        status line and key hints (bottom bar), mini map and speed slider (right
        panel), results table (inside the 3D viewport)."""
        self.status.reparentTo(self.bar)
        self.status.setAlign(TextNode.ALeft)
        self.status.setScale(0.05)
        self.status.setBg((0, 0, 0, 0))
        self.hint.reparentTo(self.bar)
        self.hint.setText(HINTS)
        self.hint.setAlign(TextNode.ALeft)
        self.hint.setScale(0.03)
        self.hint.setBg((0, 0, 0, 0))
        # mini map: bottom of the right panel
        self.mm_root.reparentTo(self.lay_right)
        self.mm_root.setScale(0.9)                    # 0.45 high: fits above the speed slider
        self.mm_root.setPos((RIGHT_W - 0.45) / 2, 0, -1.19)
        for c in self.mm_root.getChildren():          # the old "MAP (I)" caption
            if isinstance(c.node(), TextNode) and c.node().getText().startswith("MAP"):
                c.removeNode()
        # search speed: the Part 3 Slider component, in its own slot under the map
        self.speed_panel.destroy()
        self.speed_blocks = self.speed_blocks[1:]     # keep the Settings screen slider
        self.lay_speed = Slider(self.lay_right, (PAD - 0.02, 0, -1.505), (5, 200), state.reveal,
                                command=self._lay_speed_changed, width=RIGHT_W - 2 * PAD + 0.04,
                                label_text="Search speed", value_fmt="{:.0f}")
        self.speed_panel = self.lay_speed.frame
        self.speed_panel.hide()
        # results table: inside the 3D viewport, so it never sits on a panel
        self.table_root = self.lay_root.attachNewNode("results_table")
        self.table_root.setScale(1.0)
        self.panel.reparentTo(self.table_root)

    def _lay_speed_changed(self, v):
        """The speed slider in the right panel moved: store it and move the one on
        the Settings screen with it."""
        if not getattr(self, "_prefs_ready", False):
            return                           # Part 10: the saved speed is loaded after the build
        v = int(round(v))
        state.reveal = v
        self._sp_lock = True
        try:
            for val, sl in self.speed_blocks:
                val.setText(str(v))
                if abs(sl["value"] - v) > 0.5:
                    sl["value"] = v
            lay = getattr(self, "lay_speed", None)      # Part 10: this panel's own slider
            if lay is not None and abs(lay.widget["value"] - v) > 0.5:
                lay.set(v)
        finally:
            self._sp_lock = False

    # ------------------------------------------------------------ place for this window size
    def _apply_layout(self, a):
        self._lay_aspect = a
        # header + bottom bar span the whole width
        self.hdr["frameSize"] = (-a, a, -HEADER_H, 0)
        self.hdr_line["frameSize"] = (-a, a, -HEADER_H - 0.004, -HEADER_H)
        self.hdr_title.setPos(-a + 0.06, -HEADER_H / 2)
        self.hdr_tag.setPos(a - 0.06, -HEADER_H / 2)
        self.bar["frameSize"] = (-a, a, 0, BAR_H)
        self.bar_line["frameSize"] = (-a, a, BAR_H, BAR_H + 0.004)
        self.status.setPos(-a + 0.06, 0.105)
        self.hint.setPos(-a + 0.06, 0.035)
        # the two panels hug the left / right window edges
        self.lay_left.setPos(-a + GAP, 0, PANEL_TOP)
        self.lay_right.setPos(a - GAP - RIGHT_W, 0, PANEL_TOP)
        # whatever is between them is the 3D maze (the whole width during a race)
        if getattr(self, "_lay_race", False):
            vl, vr = -a + GAP, a - GAP
        else:
            vl = -a + GAP + LEFT_W + GAP
            vr = a - GAP - RIGHT_W - GAP
        self.vp_top.setPos(vl, 0, PANEL_TOP)
        self.vp_top["frameSize"] = (0, vr - vl, -0.0015, 0.0015)
        self.vp_bottom.setPos(vl, 0, PANEL_BOTTOM)
        self.vp_bottom["frameSize"] = (0, vr - vl, -0.0015, 0.0015)
        self.vp_left.setPos(vl, 0, PANEL_BOTTOM)
        self.vp_left["frameSize"] = (-0.0015, 0.0015, 0, PANEL_H)
        self.vp_right.setPos(vr, 0, PANEL_BOTTOM)
        self.vp_right["frameSize"] = (-0.0015, 0.0015, 0, PANEL_H)
        self.vp_caption.setPos((vl + vr) / 2, PANEL_TOP - 0.045)
        # the results table sits in the top-left corner of the viewport
        self.table_root.setPos(vl + 0.03, 0, PANEL_TOP - 0.03)
        # the comparison dashboard (Part 8) fills the 3D area; it is redrawn for the new size
        dw = max(1.25, min(1.95, vr - vl - 0.06))
        dh = max(0.95, PANEL_H - 0.10)
        self.dash_size = (dw, dh)
        self.dash["frameSize"] = (0, dw, -dh, 0)
        self.dash.setPos(vl + (vr - vl - dw) / 2, 0, PANEL_TOP - 0.05)
        if getattr(self, "dash_visible", False):
            self.show_dashboard()
        # keep the 3D maze inside that area (it is drawn behind the panels)
        self._vp_span = vr - vl
        self._fit_lens()

    # ------------------------------------------------------------ fit the 3D view
    def _maze_half_extent(self):
        """How far the maze reaches from the middle of the screen, in aspect2d units:
        (half width, half height) of everything that is drawn on the floor and on
        the walls. Measured from the camera that is set right now."""
        a = max(0.2, self.getAspectRatio())
        fov = self.camLens.getFov()
        tx = math.tan(math.radians(max(fov[0], 1.0)) / 2)
        tz = math.tan(math.radians(max(fov[1], 1.0)) / 2)
        half_w = half_h = 0.0
        for x in (-0.6, W - 0.4):
            for y in (-0.6, H - 0.4):
                for z in (0.0, WALL_H):
                    p = self.camera.getRelativePoint(self.render, Point3(x, y, z))
                    if p.y < 0.5:                     # behind the camera: nothing to fit
                        continue
                    half_w = max(half_w, abs(p.x / p.y / tx) * a)
                    half_h = max(half_h, abs(p.z / p.y / tz))
        return half_w, half_h

    def fit_free_camera(self):
        """Free roam starts with the WHOLE maze in the free area (before, the bottom rows
        were under the bottom bar). Only the starting position is chosen here: after that
        the player moves the camera with the arrows / E / Q / right mouse as before."""
        if not hasattr(self, "_vp_span"):
            return
        cx, cy = (W - 1) / 2, (H - 1) / 2
        centre = Point3(cx, cy, 0)
        room_w = max(0.2, self._vp_span / 2 - 0.04)
        room_h = max(0.2, min(PANEL_TOP, -PANEL_BOTTOM) - 0.04)
        # a clearly different view from the helicopter: low and diagonal, from behind the
        # start corner (the girl's corner) across the maze, with a wide perspective lens
        d = 8.0
        while d < 80:
            self.camera.setPos(cx - 0.60 * d, cy - 0.60 * d, 0.42 * d)
            self.camera.lookAt(centre)
            nw, nh = self._maze_half_extent()
            if nw <= room_w and nh <= room_h:
                break
            d += 0.5

    def _fit_lens(self):
        """The 3D maze is drawn behind the 2D frame, so a tight field of view puts the
        bottom of the maze under the bottom bar. Widen the helicopter view just
        enough that the whole maze fits in the free area between the header, the
        bottom bar and the two side panels. The other views look at the maze from
        inside it, so they keep the game's own field of view."""
        fov = getattr(self, "_cam_fov", None)
        if fov is None:                              # set_mode() has not run yet
            return
        self.camLens.setFov(fov)
        if self.S.get("mode") != "heli" or not hasattr(self, "_vp_span"):
            return
        need_w, need_h = self._maze_half_extent()
        room_w = max(0.2, self._vp_span / 2 - 0.03)
        room_h = max(0.2, min(PANEL_TOP, -PANEL_BOTTOM) - 0.03)
        k = min(1.0, room_w / max(need_w, 1e-3), room_h / max(need_h, 1e-3))
        if k >= 0.999:                               # the maze already fits
            return
        fx, fy = self.camLens.getFov()
        vx = 2 * math.degrees(math.atan(math.tan(math.radians(fx) / 2) / k))
        vy = 2 * math.degrees(math.atan(math.tan(math.radians(fy) / 2) / k))
        self.camLens.setMinFov(min(vx, vy))

    # ------------------------------------------------------------ show / hide
    def layout_show(self):
        """The game screen: the maze plus its panels."""
        self.lay_visible = True
        self._lay_sig = None
        self._lay_aspect = None
        self._refresh_legend()
        self.lay_root.show()
        self.update_layout()

    def layout_hide(self):
        """A menu screen is open: the whole frame goes away."""
        self.lay_visible = False
        self.lay_root.hide()

    # ------------------------------------------------------------ legend
    def _refresh_legend(self):
        """Compact legend for the current level (short lines that fit the panel)."""
        for n in self._lay_legend_items:
            n.destroy()
        self._lay_legend_items = []
        if not getattr(self, "lay_visible", False):
            return
        from fire2.settings import CLEAN_TERRAIN, CLEAN_FLOOR, TERRAIN_COST, C
        from fire2.textures import texture_for
        w = LEFT_W
        items = self._lay_legend_items
        z = self._lay_legend_y
        STEP = 0.052
        SW = 0.026

        def swatch(x, zc, col, kind=None):
            f = DirectFrame(parent=self.lay_left, frameColor=col,
                            frameSize=(-SW / 2, SW / 2, -SW / 2, SW / 2), pos=(x, 0, zc))
            tex = texture_for(kind) if kind else None
            if tex is not None:
                f["frameTexture"] = tex
            items.append(f)

        def row(text, cols, cost=None, kinds=(None, None)):
            x = PAD + SW / 2
            for col, kd in zip(cols, kinds):
                swatch(x, z + 0.011, col, kd)
                x += SW + 0.012
            items.append(label(self.lay_left, text, (PAD + 0.075 if len(cols) == 2 else PAD + 0.048, z),
                               kind="tiny", align=TextNode.ALeft, fg=COL.TEXT_PRIMARY, scale=0.036))
            if cost is not None:
                items.append(label(self.lay_left, str(cost), (w - PAD - 0.01, z), kind="tiny",
                                   align=TextNode.ARight, fg=COL.TEXT_MUTED, scale=0.04))

        row("Checking now", [T_YELLOW]); z -= STEP
        row("Explored", [T_SKY]); z -= STEP
        row("Final path", [T_GLOW]); z -= STEP
        row("Start / Exit", [T_LIME, C(240, 190, 40)]); z -= STEP
        if LEVELS[state.level]["show_numbers"]:
            z -= 0.012
            items.append(self._sep(self.lay_left, w, z + 0.036))
            items.append(label(self.lay_left, "TERRAIN COST", (PAD, z - 0.004), kind="tiny",
                               align=TextNode.ALeft, fg=COL.TEXT_MUTED, scale=0.03))
            z -= STEP
            for name, kind, col in (("Road", "road", C(*CLEAN_FLOOR[0])),
                                    ("Grass", "grass", CLEAN_TERRAIN["grass"]),
                                    ("Water", "water", CLEAN_TERRAIN["water"]),
                                    ("Mud", "mud", CLEAN_TERRAIN["mud"])):
                row(name, [col], cost=TERRAIN_COST[kind], kinds=(kind,)); z -= STEP
            if LEVELS[state.level].get("ambush"):
                row("Fire (blocked)", [CLEAN_TERRAIN["fire"]]); z -= STEP

    # ------------------------------------------------------------ follow the run
    def update_layout(self):
        """Called every frame from the game's update(); only touches text when
        something actually changed."""
        if not self.lay_visible:
            return
        a = self.getAspectRatio()
        if self._lay_aspect is None or abs(a - self._lay_aspect) > 1e-4:
            self._apply_layout(a)

        S = self.S
        ph = S["phase"]
        race = ph in ("race", "race_done")
        if race != getattr(self, "_lay_race", False):
            self._lay_race = race
            for n in (self.lay_left, self.lay_right, self.vp_top, self.vp_bottom,
                      self.vp_left, self.vp_right, self.vp_caption):
                n.show() if not race else n.hide()
            self.race_strip.show() if race else self.race_strip.hide()
            self._apply_layout(a)
        paused = bool(getattr(self, "ctl_paused", False)) and ph in ("search", "mark", "walk", "fire")
        name = getattr(self, "sel_algo", None) or S["name"] or "None"    # Part 6: the selected algorithm
        diff = "Custom maze" if state.custom else LEVELS[state.level]["name"]
        res = S.get("res")
        sig = (ph, name, diff, S["mode"], S["i"], len(S["order"]), len(S["path"]),
               res, state.level, state.custom is not None, paused)
        if sig == self._lay_sig:
            return
        self._lay_sig = sig

        # selected algorithm + level, highlighted in the left panel
        for algo, (hi, nm) in self.lay_algo.items():
            on = (algo == name)
            hi["frameColor"] = HL if on else (0, 0, 0, 0)
            nm.setFg(algo_rgb(algo, 1.0 if on else 0.82))
        for lv, (hi, nm) in self.lay_diff.items():
            on = (lv == state.level)
            hi["frameColor"] = HL if on else (0, 0, 0, 0)
            c = LV_COL[lv]
            nm.setFg(c if on else (c[0] * 0.82, c[1] * 0.82, c[2] * 0.82, 1))

        # the values in the right panel
        v = self.lay_val
        v["algo"].setText(name)
        v["algo"].setFg(algo_rgb(name) if name in ALGO_ORDER else COL.TEXT_MUTED)
        v["diff"].setText(f"Level {state.level}: {diff}" if not state.custom else diff)
        v["start"].setText(f"({START[0]}, {START[1]})")
        v["goal"].setText(f"({GOAL[0]}, {GOAL[1]})")
        text, col = PHASE_TEXT.get(ph, ("-", COL.TEXT_MUTED))
        if paused:
            text, col = f"Paused ({text.lower()})", COL.WARNING
        v["status"].setText(text)
        v["status"].setFg(col)
        if ph == "search":
            v["nodes"].setText(f"{S['i']} / {len(S['order'])}")
        elif ph in ("race", "race_done"):
            v["nodes"].setText("-")
        elif S["order"]:
            v["nodes"].setText(str(len(S["order"])))
        else:
            v["nodes"].setText("-")
        if res and ph not in ("race",):
            v["cost"].setText(str(res[0]))
            v["steps"].setText(str(res[1]))
        else:
            v["cost"].setText("-")
            v["steps"].setText("-")
        v["view"].setText(VIEW_NAME.get(S["mode"], "-"))
        if int(round(self.lay_speed.widget["value"])) != state.reveal:
            self.lay_speed.set(state.reveal)
