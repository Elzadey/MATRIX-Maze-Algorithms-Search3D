"""
Part 6 - MAIN VISUALIZATION CONTROLS.

Connects the buttons on the game screen to the logic the game already has.
Nothing here searches: a run is always started by the game's own start_algo(),
which calls the one set of algorithms (ALGOS in maze_search_panda3d.py:
BFS, DFS, UCS, Greedy, A*). This file only decides WHEN the game's own update()
advances (pause / step) and what the buttons say.

The bottom bar keeps one button per thing it does, nothing twice (Part 7 fix):

    Run      start the selected algorithm. While a run is paused it continues it,
             and when a run has finished it runs the same algorithm again, so the
             old Resume and Replay buttons were the same two things again.
    Pause    freeze the run where it is; the button then says Resume and
             continues from the frozen point        (ctl_paused flag in update())
    New Maze fresh random maze of the same level (N)
    Step     advance by one unit: one explored node, one path piece or one walked cell
    Reset    stop, clear the drawing, put the hero back on the start (maze is kept)
    View     one button that cycles the camera: Helicopter -> Third Person -> Free Roam
             (it was three separate buttons; H / T / F do the same from the keyboard)
    Speed    the speed slider in the right panel (state.reveal, Part 3 Slider)

Keys: Space = Run / Pause / Resume, S = Step, X = Reset, R = Replay (same as Run
when a run has finished).
"""
from direct.gui import DirectGuiGlobals as DGG

from compare.colors import ALGO_ORDER
from fire2 import state
from fire2.settings import GOAL, H, START, W
from ui.components import button
from ui.theme import COL, FONT, rgba

ACTIVE = ("search", "mark", "walk", "fire")      # phases of a single run that can be paused
CAMERAS = (("heli", "Helicopter"), ("third", "Third Person"), ("free", "Free Roam"))
RUN_BTNS = ("Run", "Pause", "Step", "Reset")
RACE_STATES = (rgba(122, 76, 196, 255), rgba(150, 100, 228, 255),
               rgba(96, 58, 160, 255), rgba(18, 18, 20, 140))


class ControlsMixin:
    # ------------------------------------------------------------ build
    def build_controls(self):
        self.sel_algo = "BFS"        # algorithm the Run button starts
        self.last_algo = None        # algorithm of the last run (R key / Run on a finished run)
        self.ctl_paused = False
        self.ctl_step = False
        self._ctl_sig = None
        self.ctl_btn = {}
        row = self.bar.attachNewNode("controls")
        row.setPos(0, 0, 0.185)
        bw, cw, gap = 0.21, 0.48, 0.02
        xw = (0.31, 0.36, 0.32, 0.33)              # Race all / Results / Dashboard / New maze widths
        total = len(RUN_BTNS) * bw + cw + sum(xw) + (len(RUN_BTNS) + len(xw)) * gap
        x = -total / 2
        acts = {"Run": self.ctl_run, "Pause": self.ctl_pause, "Step": self.ctl_step_once,
                "Reset": self.ctl_reset}
        tips = {"Run": "Run the selected algorithm (Space). While paused it continues, "
                       "when finished it runs again",
                "Pause": "Freeze the run where it is; the button then says Resume (Space)",
                "Step": "One explored cell, one path piece or one walked cell (S)",
                "Reset": "Clear the drawing and put the girl back on the start (X)"}
        for name in RUN_BTNS:
            self.ctl_btn[name] = button(row, name, (x + bw / 2, 0, 0), acts[name],
                                        kind="primary" if name == "Run" else "secondary",
                                        width=bw, height=0.085, text_scale=FONT.SMALL,
                                        tip=tips[name])
            x += bw + gap
        self.ctl_btn["cam"] = button(row, self._cam_text(), (x + cw / 2, 0, 0),
                                     self.ctl_cycle_cam, kind="secondary", width=cw,
                                     height=0.085, text_scale=FONT.SMALL,
                                     tip="Next camera: Helicopter -> Third Person -> Free Roam (H / T / F)")
        x += cw + gap
        # Race mode used to be hidden behind the A key only: it is a clear button now,
        # with its own colour, next to the other two comparison tools.
        self.ctl_btn["race"] = button(row, "Race All", (x + xw[0] / 2, 0, 0), self.in_game,
                                      kind="primary", width=xw[0], height=0.085,
                                      text_scale=FONT.SMALL, extra_args=[self.start_race],
                                      tip="Race mode (A): all five algorithms at once, on the same maze")
        self.ctl_btn["race"]["frameColor"] = RACE_STATES
        self.ctl_btn["race"]["text_fg"] = (1, 1, 1, 1)
        x += xw[0] + gap
        self.ctl_btn["results"] = button(row, "Hide Results", (x + xw[1] / 2, 0, 0),
                                         self.toggle_results, kind="secondary", width=xw[1],
                                         height=0.085, text_scale=FONT.SMALL,
                                         tip="Show or hide the Search Results table (O)")
        x += xw[1] + gap
        self.ctl_btn["dash"] = button(row, "Dashboard", (x + xw[2] / 2, 0, 0),
                                      self.toggle_dashboard, kind="secondary", width=xw[2],
                                      height=0.085, text_scale=FONT.SMALL,
                                      tip="Comparison charts of the results (D)")
        x += xw[2] + gap
        self.ctl_btn["new"] = button(row, "New Maze", (x + xw[3] / 2, 0, 0), self.ctl_new_maze,
                                     kind="secondary", width=xw[3], height=0.085,
                                     text_scale=FONT.SMALL,
                                     tip="A new random maze of the same level (N). Levels = change level")
        self.ctl_row = row
        self.accept("space", self.in_game, [self.ctl_toggle])
        self.accept("s", self.in_game, [self.ctl_step_once])
        self.accept("x", self.in_game, [self.ctl_reset])
        self.accept("o", self.in_game, [self.toggle_results])

    # ------------------------------------------------------------ helpers
    def ctl_say(self, text):
        self.status.setText(text)

    def phase(self):
        return self.S["phase"]

    def _cam_text(self):
        mode = self.S["mode"]
        name = [n for m, n in CAMERAS if m == mode]
        return "View: " + (name[0] if name else "Helicopter")

    def check_maze(self):
        """Is there a maze the search can run on? Returns (ok, reason).
        Uses the game's own BFS only to see that the exit can be reached."""
        g, c = state.grid, state.cost
        if not g or len(g) != H or len(g[0]) != W or len(c) != H:
            return False, "No maze yet - press N for a new maze."
        for what, (x, y) in (("start", START), ("exit", GOAL)):
            if g[y][x] != 0 or c[y][x] is None:
                return False, f"The {what} cell is blocked - fix the maze first."
        try:
            self.plan_from("BFS", START)
        except (KeyError, IndexError):
            return False, "No road from start to exit - press N for a new maze."
        return True, ""

    # ------------------------------------------------------------ selection
    def select_algo(self, name):
        """Click on an algorithm in the left panel: choose it (does not start it)."""
        if self.phase() == "menu" or name not in ALGO_ORDER:
            return
        if self.phase() in ("race", "race_done"):
            self.ctl_say("Race mode: press Reset first, then choose an algorithm.")
            return
        if self.phase() in ACTIVE:
            self.ctl_say(f"{self.S['name']} is running - Reset first to change algorithm.")
            return
        self.sel_algo = name
        self._lay_sig = None
        self.ctl_say(f"{name} selected - press Run.")

    # ------------------------------------------------------------ the controls
    def ctl_run(self):
        ph = self.phase()
        if ph == "menu":
            return
        if ph in ("race", "race_done"):
            self.ctl_say("Race mode: press Reset to leave the race, then Run.")
        elif ph in ACTIVE:
            if self.ctl_paused:
                self.ctl_resume()
            else:
                self.ctl_say(f"{self.S['name']} is already running (Pause or Reset).")
        else:
            self.start_algo(self.sel_algo)

    def ctl_pause(self):
        """Pause the run; the same button continues it when it is paused."""
        ph = self.phase()
        if ph == "menu":
            return
        if ph in ("race", "race_done"):
            self.ctl_say("Pause works on a single run, not on the race.")
        elif ph not in ACTIVE:
            self.ctl_say("Nothing to pause - press Run first.")
        elif self.ctl_paused:
            self.ctl_resume()
        else:
            self.ctl_paused = True
            self.ctl_say(f"{self.S['name']} paused - Pause again or Step.")

    def ctl_resume(self):
        if self.phase() == "menu":
            return
        if self.ctl_paused and self.phase() in ACTIVE:
            self.ctl_paused = False
            self.ctl_say(f"{self.S['name']} resumed.")
        else:
            self.ctl_say("Nothing is paused.")

    def ctl_toggle(self):
        """Space: Run when idle, Pause when running, Resume when paused."""
        ph = self.phase()
        if ph in ACTIVE:
            (self.ctl_resume if self.ctl_paused else self.ctl_pause)()
        else:
            self.ctl_run()

    def ctl_step_once(self):
        """One unit of progress. From idle it starts the run, paused, and takes the first unit."""
        ph = self.phase()
        if ph == "menu":
            return
        if ph in ("race", "race_done"):
            self.ctl_say("Step works on a single run, not on the race.")
            return
        if ph == "done":
            self.ctl_say("Run finished - press Run again or Reset.")
            return
        if ph == "idle":
            self.start_algo(self.sel_algo)
            if self.phase() != "search":          # start_algo refused (invalid maze)
                return
        self.ctl_paused = True
        self.ctl_step = True

    def ctl_reset(self):
        """Stop the run and clear what it drew. The maze (and its fire places) stay."""
        if self.phase() == "menu":
            return
        self.clear_run()                       # also ends a race and closes the banners
        self.reset_fire()
        S = self.S
        S.update(phase="idle", name="", path=[], order=[], i=0, pi=0, idx=1, res=None,
                 walked=[START])
        self.ctl_paused = self.ctl_step = False
        self.reset_hero()
        self.set_mode(S["mode"])               # a race may have moved the camera
        self.ctl_say("Reset - ready. Press Run.")
        self._lay_sig = None

    def ctl_new_maze(self):
        """New Maze button / N key: stop whatever runs and make a fresh maze of this level."""
        if self.phase() == "menu":
            return
        self.ctl_reset()
        self.new_maze()
        self.set_mode(self.S["mode"])
        self._lay_sig = None

    def ctl_replay(self):
        """R key: run the last algorithm again (the Run button does this too)."""
        if self.phase() == "menu":
            return
        if self.last_algo is None:
            self.ctl_say("Nothing to replay yet - press Run first.")
            return
        self.sel_algo = self.last_algo
        self.start_algo(self.last_algo)

    def ctl_cycle_cam(self):
        """The View button: next camera in the list (Helicopter -> Third Person -> Free Roam)."""
        if self.phase() == "menu":
            return
        keys = [m for m, _ in CAMERAS]
        mode = self.S["mode"]
        self.set_mode(keys[(keys.index(mode) + 1) % len(keys)] if mode in keys else keys[0])

    def ctl_camera(self, mode):
        if self.phase() == "menu":
            return
        self.set_mode(mode)

    # ------------------------------------------------------------ keep the buttons honest
    def update_controls(self):
        """Every frame (cheap): grey out what cannot be used right now."""
        if not self.lay_visible:
            return
        ph, paused = self.phase(), self.ctl_paused
        sig = (ph, paused, self.last_algo, self.S["mode"], bool(self.results),
               getattr(self, "results_hidden", False))
        if sig == self._ctl_sig:
            return
        self._ctl_sig = sig
        active = ph in ACTIVE
        can = {"Run": ph in ("idle", "done"), "Pause": active, "Step": ph in ("idle",) or active,
               "Reset": ph != "menu"}
        for name, ok in can.items():
            b = self.ctl_btn[name]
            b["state"] = DGG.NORMAL if ok else DGG.DISABLED
            b["text_fg"] = COL.TEXT_PRIMARY if ok else COL.TEXT_MUTED
        self.ctl_btn["Pause"]["text"] = "Resume" if (paused and active) else "Pause"
        self.ctl_btn["cam"]["text"] = self._cam_text()
        self.ctl_btn["results"]["text"] = ("Show Results" if getattr(self, "results_hidden", False)
                                           else "Hide Results")
        self.ctl_btn["results"]["text_fg"] = COL.TEXT_PRIMARY if self.results else COL.TEXT_MUTED
        self.ctl_btn["cam"]["text_fg"] = COL.TEXT_PRIMARY if ph != "menu" else COL.TEXT_MUTED
