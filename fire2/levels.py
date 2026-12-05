"""
Levels: level select screen (Play button / L key), choosing a level, and the color/terrain legend.
Level settings live in settings.py (LEVELS). The screens themselves are built in ui/menus.py.
"""
from direct.gui.OnscreenText import OnscreenText
from panda3d.core import TextNode

from . import state
from .settings import *  # noqa: F401,F403


class LevelsMixin:
    def build_menu(self):
        """Creates the legend (bottom-left) and all menu screens (ui/menus.py)."""
        self.legend = self.a2dBottomLeft.attachNewNode("legend")
        self.build_hud()                     # ui/hud.py: mini map + speed slider
        self.build_screens()

    def in_game(self, fn):
        if self.S["phase"] != "menu":
            fn()

    def show_menu(self):
        """L key: the level select screen."""
        self.show_screen("levels")

    def choose_level(self, lv):
        if lv not in LEVELS:
            return
        if not LEVELS[lv]["ready"]:
            self.menu_note.setText(f"Level {lv} ({LEVELS[lv]['name']}) is coming soon!")
            return
        state.level = lv
        state.custom = None                  # a normal level: random maze again
        self.hide_screens()
        self.update_legend()
        self.layout_show()               # Part 5: the game frame (header, panels, viewport, status bar)
        self.hud_show()
        self.set_mode(self.default_cam)
        self.new_maze()

    def update_legend(self):
        for c in list(self.legend.getChildren()):
            c.removeNode()
        lines = [("Bright pulsing cell = being checked now", T_YELLOW),
                 ("Light blue glow = nodes explored by the search", T_SKY),
                 ("Glowing orange line = final path", T_GLOW)]
        if LEVELS[state.level]["show_numbers"]:
            lines += [("Road = cost 1", T_ROAD), ("Grass = cost 2", T_GRASS),
                      ("Water = cost 3", T_WATER), ("Mud (bumpy) = cost 5", T_MUD)]
            if LEVELS[state.level].get("fire_rate", 0) > 0:
                lines += [("Fire = appears during the run, blocked", T_FIRE)]
        for i, (txt, col) in enumerate(lines):
            OnscreenText(text=txt, parent=self.legend, align=TextNode.ALeft,
                         pos=(0.04, 0.22 + i * 0.065), scale=0.045, fg=col,
                         shadow=(0, 0, 0, 1), bg=(0, 0, 0, 0.45))
