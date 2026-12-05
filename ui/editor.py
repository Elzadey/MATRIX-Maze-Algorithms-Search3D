"""
Part 7 - CUSTOM MAZE EDITOR.

Paint a maze on a 17 x 17 grid, check it, and play it on the normal visualization screen.
It uses the game's own maze data (fire2/state.py: grid / cost / terrain), the game's own
terrain costs (fire2.settings.TERRAIN_COST) and the game's own algorithms to check the maze.
There is no second maze system: Build / Play writes the painted cells into state.custom,
and make_maze() (maze_search_panda3d.py) copies them into the same grid the levels use.

Tools (right side):
    Brushes   Wall | Road (cost 1) | Grass (cost 2) | Mud (cost 5) | Water (cost 3)
    Place     Set Start | Set Goal
    Actions   Clear Maze | Random Maze | Validate Maze | Build / Play Maze | Back
Paint by clicking or by holding the left mouse button on the grid.
The Road brush is also the eraser: it puts a cell back to plain road, so there is
no second Eraser button for the same thing (Part 7 fix).

Rules the editor keeps by itself:
    * the border stays wall (it cannot be painted);
    * start and goal sit on open cells (road / grass / water / mud), never on a wall,
      and never on the same cell;
    * a wall brush will not paint over the start or the goal;
    * Build / Play only works when Validate says a road exists from start to goal.
Built only from the Part 3 components (ui/components.py: panel, label, button).
"""
from contextlib import contextmanager

from panda3d.core import MouseButton, Point3, TextNode

from direct.gui.DirectGui import DirectFrame

from fire2 import state
from fire2.settings import (DEFAULT_GOAL, DEFAULT_START, H, LEVEL_MEDIUM, T_GRAY, T_LIME,
                            T_RED, T_YELLOW, TERRAIN_COST, W, set_endpoints)
from ui.components import button, label
from ui.theme import COL, FONT

CM_COL = {
    "wall": (0.31, 0.42, 0.60, 1), "road": (0.95, 0.94, 0.90, 1),
    "grass": (0.65, 0.81, 0.50, 1), "mud": (0.55, 0.38, 0.24, 1),
    "water": (0.22, 0.59, 0.80, 1),
}
CM_START, CM_GOAL = (0.1, 0.8, 0.2, 1), (1, 0.82, 0.1, 1)
BRUSHES = [("wall", "Wall Brush", "Wall"), ("road", "Road Brush", "Road  (cost 1)"),
           ("grass", "Grass Brush", "Grass  (cost 2)"), ("mud", "Mud Brush", "Mud  (cost 5)"),
           ("water", "Water Brush", "Water  (cost 3)")]
OPEN = ("road", "grass", "mud")          # kinds a start / goal may stand on
TOOL_NAMES = {"start": "Set Start", "goal": "Set Goal"}


class EditorMixin:
    # ------------------------------------------------------------ build
    def build_custom_screen(self):
        f = self.new_screen("custom", 0.93)
        self.cm_s, self.cm_x0, self.cm_z0 = 0.088, -1.2, -0.66     # cell size, grid left / bottom
        label(f, "CUSTOM MAZE EDITOR", (-0.45, 0.9), kind="heading", fg=T_YELLOW)
        self.cm_kind = [["wall" if (x in (0, W - 1) or y in (0, H - 1)) else "road"
                         for x in range(W)] for y in range(H)]
        self.cm_start, self.cm_goal = DEFAULT_START, DEFAULT_GOAL
        s = self.cm_s
        self.cm_cells = []
        for y in range(H):
            self.cm_cells.append([
                DirectFrame(parent=f, frameColor=self.cm_color(x, y),
                            frameSize=(0, s * 0.93, 0, s * 0.93),
                            pos=(self.cm_x0 + x * s, 0, self.cm_z0 + y * s))
                for x in range(W)])
        self.cm_mark_s = label(f, "S", (0, 0), kind="body", fg=(0, 0, 0, 1))
        self.cm_mark_g = label(f, "G", (0, 0), kind="body", fg=(0, 0, 0, 1))
        self.cm_place_marks()

        # ---- tool panel, two columns
        c1, c2, bw, bh, step = 0.66, 1.09, 0.41, 0.075, 0.087
        ts = FONT.SMALL
        label(f, "BRUSHES", (c1, 0.76), kind="small", align=TextNode.ACenter)
        self.cm_btn = {}
        for i, (k, name, _) in enumerate(BRUSHES):
            self.cm_btn[k] = button(f, name, (c1, 0, 0.69 - i * step), self.cm_pick,
                                    kind="secondary", width=bw, height=bh, text_scale=ts,
                                    extra_args=[k])
        label(f, "PLACE", (c1, 0.22), kind="small")
        for i, (k, name) in enumerate(TOOL_NAMES.items()):
            self.cm_btn[k] = button(f, name, (c1, 0, 0.15 - i * step), self.cm_pick,
                                    kind="secondary", width=bw, height=bh, text_scale=ts,
                                    extra_args=[k])
        label(f, "ACTIONS", (c2, 0.76), kind="small")
        acts = [("Clear Maze", self.cm_clear, "secondary"), ("Random Maze", self.cm_random, "secondary"),
                ("Validate Maze", self.cm_validate, "secondary"),
                ("Build / Play Maze", self.cm_play, "primary"),
                ("Back", self.show_screen, "secondary")]
        for i, (name, cmd, kind) in enumerate(acts):
            z = 0.69 - i * step - (0.04 if i >= 3 else 0)
            button(f, name, (c2, 0, z), cmd, kind=kind, width=bw, height=bh, text_scale=ts,
                   extra_args=["main"] if name == "Back" else [])
        self.cm_info = label(f, "", (c2, -0.2), kind="tiny", align=TextNode.ACenter,
                             wordwrap=17)
        self.cm_msg = label(f, "", (-0.45, -0.78), kind="small", wordwrap=34)
        self.cm_tool = "wall"
        self.cm_pick("wall")
        if not self.cm_task_added:
            self.cm_task_added = True
            self.taskMgr.add(self.cm_poll, "custom_maze_paint")

    # ------------------------------------------------------------ drawing helpers
    def cm_color(self, x, y):
        if (x, y) == self.cm_start:
            return CM_START
        if (x, y) == self.cm_goal:
            return CM_GOAL
        return CM_COL[self.cm_kind[y][x]]

    def cm_place_marks(self):
        s = self.cm_s
        for n, (x, y) in ((self.cm_mark_s, self.cm_start), (self.cm_mark_g, self.cm_goal)):
            n.setPos(self.cm_x0 + x * s + s * 0.46, self.cm_z0 + y * s + s * 0.2)

    def cm_refresh(self):
        for y in range(H):
            for x in range(W):
                self.cm_cells[y][x]["frameColor"] = self.cm_color(x, y)
        self.cm_place_marks()

    def cm_say(self, text, ok=None):
        self.cm_msg.setText(text)
        self.cm_msg.setFg(T_GRAY if ok is None else (T_LIME if ok else T_RED))

    def cm_reset_message(self):
        self.cm_say("Pick a tool, then click or drag on the grid. The Road brush also clears "
                    "a cell back to plain road. S = start, G = goal. The border is fixed wall.")

    def cm_pick(self, tool):
        """Choose a brush or a place tool (the chosen button is marked with > <)."""
        self.cm_tool = tool
        names = {k: n for k, n, _ in BRUSHES}
        names.update(TOOL_NAMES)
        for k, b in self.cm_btn.items():
            b["text"] = ("> " + names[k] + " <") if k == tool else names[k]
            b["text_fg"] = COL.ACCENT_PRIMARY if k == tool else COL.TEXT_PRIMARY
        extra = {k: d for k, _, d in BRUSHES}
        self.cm_info.setText(
            {"start": "Click an open cell to put the start there.",
             "goal": "Click an open cell to put the exit there."}.get(tool, "Brush: " + extra.get(tool, "")))

    # ------------------------------------------------------------ editing
    def cm_paint(self, x, y):
        """Apply the chosen tool to cell (x, y). Returns True when the grid changed."""
        if x in (0, W - 1) or y in (0, H - 1):
            return False                                     # the border is fixed
        t, here = self.cm_tool, (x, y)
        if t in ("start", "goal"):
            other = self.cm_goal if t == "start" else self.cm_start
            if self.cm_kind[y][x] not in OPEN:
                self.cm_say(f"{TOOL_NAMES[t]}: not on a {self.cm_kind[y][x]} cell - pick an open cell.", False)
                return False
            if here == other:
                self.cm_say("Start and goal cannot be on the same cell.", False)
                return False
            if t == "start":
                self.cm_start = here
            else:
                self.cm_goal = here
            self.cm_refresh()
            self.cm_say(f"{'Start' if t == 'start' else 'Goal'} set to ({x}, {y}).")
            return True
        kind = t
        if here in (self.cm_start, self.cm_goal) and kind not in OPEN:
            self.cm_say("The start and goal stay on open cells - move them first.", False)
            return False
        if self.cm_kind[y][x] != kind:
            self.cm_kind[y][x] = kind
            self.cm_cells[y][x]["frameColor"] = self.cm_color(x, y)
            return True
        return False

    def cm_poll(self, task):
        """Painting: while the left mouse button is down over the grid, apply the tool to the cell."""
        if (self.S["phase"] == "menu" and self.menu_screen == "custom"
                and self.mouseWatcherNode is not None and self.mouseWatcherNode.hasMouse()
                and self.mouseWatcherNode.isButtonDown(MouseButton.one())):
            m = self.mouseWatcherNode.getMouse()
            p = self.aspect2d.getRelativePoint(self.render2d, Point3(m.getX(), 0, m.getY()))
            x = int((p.getX() - self.cm_x0) // self.cm_s)
            y = int((p.getZ() - self.cm_z0) // self.cm_s)
            if (self.cm_x0 <= p.getX() and self.cm_z0 <= p.getZ()
                    and 0 <= x < W and 0 <= y < H):
                self.cm_paint(x, y)
        return task.cont

    def cm_clear(self):
        """Every inner cell back to road; start and goal back to the corners."""
        for y in range(1, H - 1):
            for x in range(1, W - 1):
                self.cm_kind[y][x] = "road"
        self.cm_start, self.cm_goal = DEFAULT_START, DEFAULT_GOAL
        self.cm_refresh()
        self.cm_say("Maze cleared: all road.")

    def cm_random(self):
        """Load a random maze made by the game's own generator, then change it as you like."""
        old_level, old_custom = state.level, state.custom
        state.level, state.custom = LEVEL_MEDIUM, None
        try:
            self.make_maze_fn()
            for y in range(H):
                for x in range(W):
                    if state.grid[y][x] == 1:
                        self.cm_kind[y][x] = "wall"
                    else:
                        k = state.terrain[y][x]
                        self.cm_kind[y][x] = k if k in ("road", "grass", "mud", "water") else "road"
        finally:
            state.level, state.custom = old_level, old_custom
        self.cm_start, self.cm_goal = DEFAULT_START, DEFAULT_GOAL
        self.cm_refresh()
        self.cm_say("Random maze loaded. Edit it, then Validate or Build / Play.")

    # ------------------------------------------------------------ the painted maze as game data
    def cm_build(self):
        """The painted cells in the game's own format: (grid, cost, terrain)."""
        g = [[1 if k == "wall" else 0 for k in row] for row in self.cm_kind]
        c = [[None if k == "wall" or TERRAIN_COST[k] is None else TERRAIN_COST[k]
              for k in row] for row in self.cm_kind]
        t = [["road" if k == "wall" else k for k in row] for row in self.cm_kind]
        return g, c, t

    @contextmanager
    def cm_loaded(self):
        """Put the painted maze into the game's data for a moment (so the game's own algorithms
        can look at it) and always put the previous maze back."""
        g, c, t = self.cm_build()
        old = ([r[:] for r in state.grid], [r[:] for r in state.cost],
               [r[:] for r in state.terrain])
        from fire2 import settings
        old_ends = (settings.START, settings.GOAL)
        state.grid[:], state.cost[:], state.terrain[:] = g, c, t
        set_endpoints(self.cm_start, self.cm_goal)
        try:
            yield
        finally:
            state.grid[:], state.cost[:], state.terrain[:] = old
            set_endpoints(*old_ends)

    def cm_check(self):
        """Returns (ok, message). Uses the game's own UCS to find the cheapest road."""
        sx, sy = self.cm_start
        gx, gy = self.cm_goal
        if self.cm_start == self.cm_goal:
            return False, "Start and goal are on the same cell."
        for what, (x, y) in (("start", self.cm_start), ("goal", self.cm_goal)):
            if self.cm_kind[y][x] not in OPEN:
                return False, f"The {what} is on a {self.cm_kind[y][x]} cell - move it to an open cell."
        with self.cm_loaded():
            try:
                path, order = self.plan_from("UCS", self.cm_start)
                cost = sum(state.cost[y][x] for x, y in path[1:])
            except (KeyError, IndexError):
                return False, "No road from start to goal. Open a path (walls block)."
        return True, f"Valid: a road exists. Cheapest cost {cost}, {len(path) - 1} steps."

    def cm_validate(self):
        ok, msg = self.cm_check()
        self.cm_say(msg, ok)
        return ok

    def cm_play(self):
        """Build / Play: validate, load into the game's maze data, open the visualization screen."""
        ok, msg = self.cm_check()
        if not ok:
            self.cm_say("Cannot play: " + msg, False)
            return
        state.custom = self.cm_build()
        state.custom_ends = (self.cm_start, self.cm_goal)
        state.level = LEVEL_MEDIUM                  # numbers on grass / mud, no fire
        self.hide_screens()
        self.update_legend()
        self.layout_show()                          # Part 5: header, panels, viewport, status bar
        self.hud_show()
        self.set_mode(self.default_cam)
        self.new_maze()                             # make_maze() copies state.custom into the game grid
