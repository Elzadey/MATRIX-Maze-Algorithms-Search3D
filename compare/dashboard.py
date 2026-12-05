"""
Part 8 - ALGORITHM COMPARISON DASHBOARD (presentation only).

The panel shows the five algorithms side by side on the four metrics of Part 8:

    Execution time (ms) | Explored nodes | Path length (steps) | Path cost

    * a comparison table with the real numbers of every run (cost, steps,
      explored nodes, time, optimality, the data structure each algorithm uses)
    * four bar charts, one per metric, in the algorithm colours used everywhere
      else in the game (compare/colors.py); the best bar of each chart is lime
    * a foot line naming the winner and what the numbers say

Every number is read from compare/metrics.py, which reads self.results - the
tuple the game stores after each real run. Nothing is estimated here, and this
file draws only: no search, no arithmetic beyond bar heights.

Keys: D shows / hides it. It opens by itself when a race (A) finishes.
While it is open the small results table steps aside, so the same numbers are
never on screen twice.
"""
from direct.gui.DirectGui import DirectFrame
from panda3d.core import TextNode

from fire2 import state
from fire2.settings import LEVELS
from ui.components import label
from ui.theme import COL, FONT

from .colors import algo_rgb
from .metrics import BY_KEY, CHART_ORDER, Comparison, fmt_pct

LIME = COL.SUCCESS
ROW_H = 0.055                 # one table row
BAR_W, BAR_GAP = 0.055, 0.016  # one bar in a chart
SHORT_NAME = {"Greedy": "Grdy"}   # the only name that does not fit under a bar
BAR_H = 0.20                  # the tallest bar of a chart


class DashboardMixin:
    # ------------------------------------------------------------ build / show
    def build_dashboard(self):
        """The panel itself; its size and place come from ui/layout.py."""
        self.dash = DirectFrame(parent=self.aspect2d, frameColor=(0.02, 0.03, 0.05, 0.92),
                                frameSize=(0, 1.95, -1.36, 0), pos=(0, 0, 0.25))
        self.dash.hide()
        self.dash_items = []
        self.dash_visible = False
        self.dash_size = (1.95, 1.36)
        if not hasattr(self, "results_source"):
            self.results_source = ""         # "single" / "race": where the numbers came from

    def toggle_dashboard(self):
        if self.S["phase"] == "menu":
            return
        if not self.results:
            self.status.setText("No results yet - press A (race all) or 1-5 then Run")
            return
        self.hide_dashboard() if self.dash_visible else self.show_dashboard()

    def _dash_world(self, on):
        """Part 8: the 3D scene and the race strip step aside while the panel is open,
        so the panel is the only thing on screen and nothing shows through it."""
        if on:
            self.render.show()
            if self.S.get("phase") == "race":
                strip = getattr(self, "race_strip", None)
                if strip is not None:
                    strip.show()
        else:
            self.render.hide()
            strip = getattr(self, "race_strip", None)
            if strip is not None:
                strip.hide()

    def hide_dashboard(self):
        self.dash_visible = False
        self.dash.hide()
        self._dash_world(True)               # the race mazes come back
        if self.results:
            self.show_table()                # the small table comes back

    def comparison(self):
        """The numbers for this set of results (calculated in compare/metrics.py)."""
        src = getattr(self, "results_source", "")
        if state.custom:
            maze = "custom maze"
        else:
            maze = f"level {state.level}: {LEVELS[state.level]['name']}"
        return Comparison(self.results, source=src, maze=maze)

    def show_dashboard(self):
        """(Re)draw the table and the four charts from the real results, then show it."""
        for it in self.dash_items:
            it.destroy()
        self.dash_items.clear()
        self.dash_visible = True
        self.dash.show()
        for n in (getattr(self, "panel", None), getattr(self, "table_root", None),
                  getattr(self, "vp_caption", None)):
            if n:
                n.hide()                     # the dashboard carries the same table
        self._dash_world(False)              # race mazes hidden behind the panel
        w, h = self.dash_size
        self.dash["frameSize"] = (0, w, -h, 0)
        add = self._dash_add

        cmp_ = self.comparison()
        add(label(self.dash, "ALGORITHM COMPARISON", (0.05, -0.06), kind="heading",
                  align=TextNode.ALeft))
        add(label(self.dash, cmp_.count_text, (0.05, -0.105), kind="tiny",
                  align=TextNode.ALeft, fg=COL.TEXT_MUTED))
        add(label(self.dash, f"{cmp_.source_text}  |  {cmp_.maze}", (w - 0.05, -0.105),
                  kind="tiny", align=TextNode.ARight, fg=COL.ACCENT_SECONDARY))
        if not cmp_.names:
            add(label(self.dash, "No results yet - run an algorithm (1-5, then Run) or race all (A).",
                      (w / 2, -0.4), kind="body", fg=COL.TEXT_MUTED))
            add(label(self.dash, "D closes this panel", (w / 2, -h + 0.05), kind="tiny",
                      fg=COL.TEXT_MUTED))
            return

        self._dash_rule(0.05, w - 0.05, -0.135)
        y = self._dash_table(cmp_, w)
        self._dash_rule(0.05, w - 0.05, y - 0.015)
        y = self._dash_charts(cmp_, w, y - 0.06)
        for i, line in enumerate(cmp_.notes()):
            add(label(self.dash, line, (0.05, y - 0.05 - i * 0.038), kind="tiny",
                      align=TextNode.ALeft, fg=COL.TEXT_MUTED))
        add(label(self.dash, cmp_.headline(), (0.05, y - 0.05 - len(cmp_.notes()) * 0.038 - 0.02),
                  kind="small", align=TextNode.ALeft, fg=LIME))
        add(label(self.dash, "Best value of every column is lime  |  D closes this panel",
                  (w - 0.05, -h + 0.045), kind="tiny", align=TextNode.ARight,
                  fg=COL.TEXT_MUTED))

    # ------------------------------------------------------------ small helpers
    def _dash_add(self, item):
        self.dash_items.append(item)
        return item

    def _dash_rule(self, x0, x1, y, color=None):
        """A one-pixel divider line across the panel."""
        self._dash_add(DirectFrame(parent=self.dash, frameColor=color or COL.BORDER,
                                   frameSize=(x0, x1, y - 0.0012, y + 0.0012)))

    # ------------------------------------------------------------ the table
    # (header, x as a share of the panel width, alignment)
    COLS = (("Algorithm", 0.05, TextNode.ALeft), ("Cost", 0.31, TextNode.ARight),
            ("Steps", 0.39, TextNode.ARight), ("Nodes", 0.48, TextNode.ARight),
            ("Time (ms)", 0.60, TextNode.ARight), ("Optimality", 0.74, TextNode.ARight),
            ("Structure", 0.80, TextNode.ALeft))

    def _dash_table(self, cmp_, w):
        """Header + one row per algorithm. Returns the y of the last row."""
        add = self._dash_add
        for text, fx, align in self.COLS:
            if text == "Optimality":
                text = cmp_.optimal_label    # "Optimality"
            add(label(self.dash, text, (fx * w, -0.175), kind="tiny", align=align,
                      fg=COL.TEXT_MUTED, scale=0.026))
        y = -0.235
        for name in cmp_.rows:
            if name == cmp_.winner:
                add(DirectFrame(parent=self.dash, frameColor=(0.10, 0.30, 0.13, 0.85),
                                frameSize=(0.03, w - 0.035, y - 0.018, y + 0.038)))
            cells = [(name, 0.05, algo_rgb(name), None),
                     (str(cmp_.value(name, "cost")), 0.31, None, "cost"),
                     (str(cmp_.value(name, "steps")), 0.39, None, "steps"),
                     (str(cmp_.value(name, "nodes")), 0.48, None, "nodes"),
                     (BY_KEY["time"].text(cmp_.value(name, "time")), 0.60, None, "time"),
                     (fmt_pct(cmp_.optimal_pct(name)), 0.74, None, None),
                     (cmp_.structure(name), 0.80, COL.TEXT_MUTED, None)]
            for (text, fx, own, key), (_, _, align) in zip(cells, self.COLS):
                best = bool(key) and cmp_.is_best(name, key)
                fg = LIME if best else (own or COL.TEXT_PRIMARY)
                add(label(self.dash, text, (fx * w, y), kind="small", align=align,
                          fg=fg, scale=0.032))
            y -= ROW_H
        return y + ROW_H - 0.02

    # ------------------------------------------------------------ the charts
    def _dash_charts(self, cmp_, w, top):
        """Four bar charts in a row (time, nodes, steps, cost). Returns their bottom y."""
        add = self._dash_add
        span = (w - 0.10) / 4
        base = top - 0.30
        for ci, key in enumerate(CHART_ORDER):
            m = BY_KEY[key]
            cx = 0.05 + ci * span
            vals = [cmp_.value(n, m) for n in cmp_.names]
            hi = max(vals) if vals else 0
            add(label(self.dash, m.label, (cx, top), kind="tiny", align=TextNode.ALeft,
                      fg=COL.TEXT_MUTED, scale=0.028))
            add(DirectFrame(parent=self.dash, frameColor=COL.BORDER,
                            frameSize=(cx, cx + span - 0.04, base - 0.0012, base + 0.0012)))
            x0 = cx + 0.05
            for i, name in enumerate(cmp_.names):
                v = vals[i]
                bh = 0.018 + (BAR_H - 0.018) * (v / hi if hi else 0)
                x = x0 + i * (BAR_W + BAR_GAP)
                best = cmp_.is_best(name, key)
                if best:                       # lime outline behind the winning bar
                    add(DirectFrame(parent=self.dash, frameColor=LIME,
                                    frameSize=(x - 0.004, x + BAR_W + 0.004,
                                               base - 0.004, base + bh + 0.004)))
                add(DirectFrame(parent=self.dash, frameColor=algo_rgb(name),
                                frameSize=(x, x + BAR_W, base, base + bh)))
                add(label(self.dash, m.text(v), (x + BAR_W / 2, base + bh + 0.008),
                          kind="tiny", fg=LIME if best else COL.TEXT_PRIMARY, scale=0.022))
                add(label(self.dash, SHORT_NAME.get(name, name), (x + BAR_W / 2, base - 0.035),
                          kind="tiny", fg=algo_rgb(name), scale=0.026))
        return base - 0.055
