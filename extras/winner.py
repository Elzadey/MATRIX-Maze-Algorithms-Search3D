"""
Winner banner + optimality (the "Run all / Race all" result).

Rules (same as the mockup, plus optimality):
  1. only paths with the LOWEST cost qualify  (= the optimal solutions)
  2. among them the one with the FEWEST expanded nodes wins
  3. optimality % = best_cost / algorithm_cost * 100
        the optimal algorithm(s) = 100 %, a worse path = less than 100 %
        (example: best cost 34, an algorithm that paid 170 -> 20 %)
"""
from direct.gui.DirectGui import DirectFrame
from direct.gui.OnscreenText import OnscreenText
from direct.task import Task
from panda3d.core import TextNode


# The rules themselves live in the calculation layer (Part 8); imported here so
# every part of the game keeps using the same ones.
from compare.metrics import fmt_pct, optimality, pick_winner      # noqa: E402,F401


class WinnerMixin:
    def build_winner(self):
        self.win_items = []
        self.win_frame = None
        self.win_visible = False

    def hide_winner(self):
        self.win_visible = False
        self.taskMgr.remove("hide_winner")
        for it in self.win_items:
            try:
                it.destroy()
            except Exception:
                pass
        self.win_items.clear()
        self.win_frame = None

    def toggle_winner(self):
        if self.win_visible:
            self.hide_winner()
        elif len(self.results) >= 2:
            self.show_winner()
        else:
            self.status.setText("Winner banner needs at least 2 results (A = race all)")

    def show_winner(self, seconds=6.0):
        """Golden banner: crown, WINNER, algorithm, cost | nodes, and its optimality."""
        self.hide_winner()
        if len(self.results) < 2:
            return
        res = self.results
        win = pick_winner(res)
        opt = optimality(res)
        c, s, n, ms = res[win]
        optimal = [k for k in res if opt[k] >= 99.995]
        self.win_visible = True

        f = DirectFrame(parent=self.aspect2d, frameColor=(0.99, 0.80, 0.12, 0.96),
                        frameSize=(-0.62, 0.62, -0.27, 0.27), pos=(0, 0, -0.45), sortOrder=50)
        self.win_frame = f
        self.win_items.append(f)
        DirectFrame(parent=f, frameColor=(0.35, 0.22, 0.02, 1),
                    frameSize=(-0.64, 0.64, -0.29, -0.27))        # dark edge below
        # little crown: band + three spikes
        crown = (0.35, 0.22, 0.02, 1)
        DirectFrame(parent=f, frameColor=crown, frameSize=(-0.07, 0.07, 0.17, 0.195))
        for dx, h in ((-0.06, 0.235), (0, 0.255), (0.06, 0.235)):
            DirectFrame(parent=f, frameColor=crown, frameSize=(dx - 0.012, dx + 0.012, 0.195, h))
        for txt, z, sc, col in (
                ("WINNER", 0.095, 0.06, (0.35, 0.22, 0.02, 1)),
                (win, -0.03, 0.14, (0.08, 0.05, 0.02, 1)),
                (f"cost {c}  |  {n} nodes", -0.11, 0.05, (0.2, 0.13, 0.03, 1)),
                (f"Optimal solution: {', '.join(optimal)}  (100%)", -0.18, 0.04, (0.2, 0.13, 0.03, 1)),
                (f"{win} optimality: {fmt_pct(opt[win])}", -0.235, 0.034, (0.35, 0.22, 0.02, 1))):
            OnscreenText(text=txt, parent=f, pos=(0, z), scale=sc, fg=col, align=TextNode.ACenter)
        f.setScale(0.5)
        f.scaleInterval(0.35, 1.0, blendType="easeOut").start()
        self.status.setText(f"WINNER: {win} | cost {c} | optimal: {', '.join(optimal)}")
        self.taskMgr.doMethodLater(seconds, lambda t: (self.hide_winner(), Task.done)[1], "hide_winner")
