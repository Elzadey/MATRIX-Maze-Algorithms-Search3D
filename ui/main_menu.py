"""
Part 4 - MAIN MENU.

The main menu screen lives here, in its own module. It is assembled only from
the theme (ui/theme.py) and the reusable components (ui/components.py):
    panel()  label()  button()

It owns no game logic. Each button just asks the application to go somewhere
through the navigation interface below, so the menu never needs to know how a
destination screen works:

    MENU_ENTRIES   the data table: label, destination key, button style
    navigate(dest) one entry point for every button (ui/menus.py, MenuMixin)
    QUIT           the one destination that is not a screen: leave the program

Navigation targets today (all are existing screens, see ui/menus.py):
    "levels"    Play         -> level select (Easy / Medium / Hard)
    "custom"    Custom Maze  -> custom maze editor
    "howto"     How to Play  -> instructions
    "settings"  Settings     -> sound / mini map / camera / speed
    QUIT        Exit         -> close the program

Adding a screen later = register it in self.scr under a name and put that name
in MENU_ENTRIES. If a destination is not registered, navigate() says so on the
menu itself and does nothing else: no fake screen is invented for it.
"""
import sys

from panda3d.core import TextNode

from ui.components import button, label, panel
from ui.theme import COL, FONT, SPACE

QUIT = "__quit__"          # not a screen: closes the application

# (button text, destination, kind)   top to bottom, in the order they are shown
MENU_ENTRIES = [
    ("Play",        "levels",   "primary"),
    ("Custom Maze", "custom",   "primary"),
    ("How to Play", "howto",    "secondary"),
    ("Settings",    "settings", "secondary"),
    ("Exit",        QUIT,       "secondary"),
]

SUBTITLE = "BFS   |   DFS   |   UCS   |   Greedy   |   A*"
TAGLINE = "Watch search algorithms find their way through a 3D maze"
FOOTER = "Click a button to begin     -     Esc closes the game from this screen"

# layout (aspect2d units)
CARD = (-0.62, 0.62, -0.80, 0.82)        # the central card: left, right, bottom, top
BTN_W, BTN_H, BTN_STEP = 0.9, 0.115, 0.15
FIRST_BTN_Z = 0.20


class MainMenuMixin:
    """Builds the main menu and provides the navigation interface for it.
    Mixed into MenuMixin (ui/menus.py); expects self.scr, self.new_screen(),
    self.show_screen(name) from there."""

    # ------------------------------------------------------------ navigation interface
    def navigate(self, dest):
        """Single entry point used by every main menu button."""
        if dest == QUIT:
            sys.exit()
        if dest in self.scr:
            self.show_screen(dest)
            return
        # destination screen not built yet: say so, change nothing else
        self.mm_note.setText("This screen is not available yet.")

    # ------------------------------------------------------------ build
    def build_main_screen(self):
        root = self.new_screen("main", 0.86)                 # full-screen dim backdrop
        self.mm_buttons = {}


        # central card
        card = panel(root, CARD, color=COL.BG_SECONDARY)

        # title block
        label(card, "MAZE", (0, 0.62), kind="title", scale=0.19, fg=COL.TEXT_PRIMARY)
        label(card, "SEARCH 3D", (0, 0.47), kind="title", scale=0.15, fg=COL.ACCENT_PRIMARY)
        label(card, SUBTITLE, (0, 0.35), kind="small", fg=COL.ACCENT_SECONDARY)
        panel(card, (-0.4, 0.4, 0.315, 0.319), color=COL.BORDER, bordered=False)
        label(card, TAGLINE, (0, 0.27), kind="tiny")

        # buttons
        z = FIRST_BTN_Z - 0.02
        for text, dest, kind in MENU_ENTRIES:
            b = button(card, text, (0, 0, z), self.navigate, kind=kind,
                       width=BTN_W, height=BTN_H, text_scale=FONT.HEADING, extra_args=[dest])
            if dest == QUIT:
                b["text_fg"] = COL.ERROR
            self.mm_buttons[dest] = b
            z -= BTN_STEP

        # notice line (empty unless a destination is missing) and footer hint
        self.mm_note = label(card, "", (0, CARD[2] + 0.17), kind="small", fg=COL.WARNING)
        label(card, FOOTER, (0, CARD[2] + SPACE.MD), kind="tiny")
