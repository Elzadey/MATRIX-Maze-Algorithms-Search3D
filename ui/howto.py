"""
Part 9 - HOW TO PLAY.

One screen with four tabs, each a section of its own:

    1. Search Algorithms   BFS | DFS | UCS | Greedy Best First | A*
    2. Data Structures     Queue | Stack | Priority Queue | Heuristic (and g)
    3. Maze Elements       start, goal, walls, terrain, obstacles, dynamic fire
    4. Controls            character, cameras, run/pause/step/reset, speed

The text is written from the code that actually runs, not from a general
description: the algorithm behaviour from maze_search_panda3d.py (bfs, dfs,
best_first with its g / h / g+h keys), the costs from TERRAIN_COST and LEVELS
in fire2/settings.py, the fire rules from fire2/ambush.py (IGNITE_DIST,
BURN_STEPS) and the controls from ui/controls.py. Nothing is described that the
project does not do.

Built only from the Part 3 building blocks (ui/components.py) and the theme
(ui/theme.py): panel, label, button.
"""
from direct.gui.DirectGui import DirectFrame
from panda3d.core import TextNode

from compare.colors import algo_rgb
from ui.components import button, label, panel
from ui.theme import COL, FONT

# (key, tab label) - the tab bar, left to right
TABS = [("algos", "Search Algorithms"), ("structures", "Data Structures"),
        ("maze", "Maze Elements"), ("controls", "Controls")]

ACC = COL.ACCENT_PRIMARY
SEC = COL.ACCENT_SECONDARY
TXT = COL.TEXT_PRIMARY
MUT = COL.TEXT_MUTED

# Each tab: a list of blocks (term, colour, sub-title, lines).
CONTENT = {
    "algos": [
        ("BFS", algo_rgb("BFS"), "Breadth First Search   -   Queue (FIFO)",
         ["Checks every cell one step away, then two steps, and so on: the first path it finds has the fewest steps.",
          "It ignores terrain cost (mud counts the same as road), so its path can still be expensive."]),
        ("DFS", algo_rgb("DFS"), "Depth First Search   -   Stack (LIFO)",
         ["Follows one road as far as it goes, then backs up to the last crossing. Fast, and it finds a path.",
          "The path is usually long and it is not the cheapest one."]),
        ("UCS", algo_rgb("UCS"), "Uniform Cost Search   -   Priority Queue keyed on g",
         ["Always expands the cell with the lowest cost paid so far, so the path it returns is the cheapest.",
          "It explores many cells, because it spreads out in every direction by cost."]),
        ("Greedy", algo_rgb("Greedy"), "Greedy Best First Search   -   Priority Queue keyed on h",
         ["Always expands the cell closest to the exit, so it gets there quickly.",
          "It ignores the cost already paid, so the path is often longer or more expensive than UCS / A*."]),
        ("A*", algo_rgb("A*"), "A* Search   -   Priority Queue keyed on g + h",
         ["Cost so far plus the distance still to go: the cheapest path like UCS, with far fewer explored cells.",
          "With the Manhattan distance as h it is optimal on this grid."]),
        ("", MUT, "",
         ["All five run on the same maze with the same start and exit. Keys 1-5, or click a name in the left panel",
          "and press Run. A runs all five at once (a race on the same maze) and D compares the results."]),
    ],
    "structures": [
        ("Queue (FIFO)", ACC, "first in, first out",
         ["BFS puts the neighbours at the back and takes the next cell from the front, so it spreads out in rings."]),
        ("Stack (LIFO)", ACC, "last in, first out",
         ["DFS puts the neighbours on top and takes the newest one, so it dives down one road first."]),
        ("Priority Queue", ACC, "always gives back the smallest key",
         ["UCS keys on g, Greedy on h, A* on g + h. It is Python's heapq, so the cheapest key comes out first."]),
        ("Heuristic  h", SEC, "the estimate of the distance still to go",
         ["h = |dx| + |dy| from the cell to the exit (Manhattan distance). It only guides the search; the real",
          "cost of a step is always TERRAIN_COST, never the heuristic."]),
        ("Cost  g", SEC, "the real cost already paid",
         ["g = the sum of TERRAIN_COST over the cells walked from the start: road 1, grass 2, water 3, mud 5."]),
        ("", MUT, "",
         ["The left panel of the game screen shows the data structure of the selected algorithm."]),
    ],
    "maze": [
        ("Start and goal", COL.SUCCESS, "green cell and gold chest",
         ["The search runs from the start to the exit. In a custom maze both can be moved (Set Start / Set Goal)."]),
        ("Walls", COL.ACCENT_SECONDARY, "blue blocks",
         ["Never walkable: the search and the character go around them. The border of the maze is always wall."]),
        ("Normal terrain", TXT, "road   -   cost 1",
         ["The cheapest cell to walk on. The number printed on a tile is its cost (levels 2 and 3)."]),
        ("Weighted terrain", COL.WARNING, "grass cost 2   |   water cost 3   |   mud cost 5",
         ["Walkable but expensive: the path costs more and the character walks slower over it.",
          "Water is walkable too (cost 3); only walls and fire block the road."]),
        ("Dynamic fire", COL.ERROR, "Hard level only",
         ["Fire places are chosen when the maze is made. When the character gets within 2 cells, fire lights up",
          "there. She keeps walking; only when the NEXT cell on her path is burning does she stop and plan a new",
          "path from where she stands. The fire goes out after 8 of her steps. In Race All the same fires light",
          "at the same moments on all five boards."]),
        ("", MUT, "",
         ["The legend in the left panel shows the costs of the current level (they come from TERRAIN_COST)."]),
    ],
    "controls": [
        ("Character movement", ACC, "she walks the final path by herself",
         ["After the search the girl follows the orange path to the exit. Walking speed follows the speed slider;",
          "mud slows her down."]),
        ("Camera modes", ACC, "Helicopter   |   Third Person   |   Free Roam",
         ["Helicopter: the whole maze from above. Third person: behind the girl. Free roam: arrows to move,",
          "E / Q up and down, hold the right mouse button to look around. Keys H / T / F, or the View button."]),
        ("Run / Pause / Step / Reset", ACC, "the buttons in the bottom bar",
         ["Run starts the selected algorithm (it also continues a paused run and repeats a finished one).",
          "Pause freezes the run and the button becomes Resume. Step moves one explored cell, one piece of the",
          "path, or one step of the walk. Reset clears the drawing and keeps the maze. Keys: Space, S, X."]),
        ("Visualization speed", ACC, "5 - 200 explored cells per second",
         ["The slider in the right panel (the same value as in Settings): slow to follow the algorithm step by",
          "step, fast to see the result."]),
        ("Other keys", MUT, "",
         ["A race all five   |   D comparison dashboard   |   W winner   |   N new maze   |   L levels",
          "I mini map   |   M sound   |   Esc back / menu"]),
    ],
}


class HowToMixin:
    # ------------------------------------------------------------ build
    def build_howto(self):
        """The How to Play screen: title, tab bar, content card, Back."""
        f = self.new_screen("howto", 0.93)
        self.howto_tab = TABS[0][0]
        self.howto_items = []
        label(f, "HOW TO PLAY", (0, 0.86), kind="heading", scale=0.10)
        bw, gap = 0.64, 0.02
        x = -(len(TABS) * bw + (len(TABS) - 1) * gap) / 2 + bw / 2
        self.howto_btn = {}
        for key, text in TABS:
            self.howto_btn[key] = button(f, text, (x, 0, 0.72), self.howto_show,
                                         kind="secondary", width=bw, height=0.095,
                                         text_scale=FONT.SMALL, extra_args=[key])
            x += bw + gap
        self.howto_border = DirectFrame(parent=f, frameColor=COL.BORDER,
                                        frameSize=(-1.185, 1.185, -0.805, 0.625))
        self.howto_card = panel(f, (-1.18, 1.18, -0.80, 0.62), color=COL.BG_SECONDARY,
                                bordered=False)
        button(f, "Back", (0, 0, -0.92), self.show_screen, kind="secondary", width=0.5,
               height=0.1, text_scale=FONT.SMALL, extra_args=["main"])
        self.howto_show(TABS[0][0])

    # ------------------------------------------------------------ tabs
    def howto_show(self, key):
        """Show one tab (clicked in the tab bar). Rebuilds only the card's content."""
        if key not in CONTENT:
            return
        self.howto_tab = key
        for it in self.howto_items:
            it.destroy()
        self.howto_items = []
        for k, b in self.howto_btn.items():
            on = (k == key)
            b["text_fg"] = ACC if on else COL.TEXT_PRIMARY
            b["frameColor"] = ((0.16, 0.24, 0.42, 0.95), (0.35, 0.45, 0.75, 1),
                               (0.24, 0.32, 0.52, 1), (0.1, 0.1, 0.1, 0.6)) if on else \
                              ((0.09, 0.11, 0.17, 0.95), (0.20, 0.22, 0.31, 1),
                               (0.14, 0.16, 0.23, 1), (0.07, 0.07, 0.08, 0.6))
        z = 0.50
        for term, col, sub, lines in CONTENT[key]:
            if term:
                self._howto_text(term, (-1.10, z), 0.040, col)
                z -= 0.040
                if sub:
                    self._howto_text(sub, (-1.10, z), 0.030, MUT)
                    z -= 0.034
            for line in lines:
                self._howto_text(line, (-1.10, z), 0.031, TXT if term else MUT)
                z -= 0.040
            z -= 0.024
        # the card hugs the text of the open tab
        bottom = min(-0.30, z + 0.006)
        self.howto_card["frameSize"] = (-1.18, 1.18, bottom, 0.62)
        self.howto_border["frameSize"] = (-1.185, 1.185, bottom - 0.005, 0.625)

    def _howto_text(self, text, pos, scale, fg):
        it = label(self.howto_card, text, pos, kind="tiny", align=TextNode.ALeft,
                   fg=fg, scale=scale)
        self.howto_items.append(it)
        return it
